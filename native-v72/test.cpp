#include "mip_rows.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <memory>
#include <random>
using m2vk::work::MipShadow;
int main(){
 auto c=std::make_unique<MipShadow>();
 std::mt19937 rng(72);
 std::array<unsigned char,6*32*4> data{};
 constexpr auto n=data.size();
 for(unsigned i=0;i<50000;++i){
    const uint64_t id=1+i*8;
    auto v=c->acquirePartial(id,n);assert(v.data);
    std::array<bool,192> valid{};
    for(unsigned j=0;j<20;++j){
        unsigned s=rng()%192;
        assert(v.known(s/32,s%32)==valid[s]);
        for(unsigned k=0;k<4;++k)data[s*4+k]=static_cast<unsigned char>(rng());
        std::memcpy(v.data+s*4,data.data()+s*4,4);
        v.mark(s/32,s%32);valid[s]=true;
        auto hit=c->findView(id,n);assert(hit.data==v.data);
        for(unsigned t=0;t<192;++t){assert(hit.known(t/32,t%32)==valid[t]);if(valid[t])assert(!std::memcmp(hit.data+t*4,data.data()+t*4,4));}
    }
    assert(!c->find(id,n));
    assert(!c->findView(id,n-1).data);
    if(i%3==0){c->remember(id,data.data(),n);assert(c->find(id,n));}
    if(i%2==0){c->forget(id);assert(!c->findView(id,n).data);}
 }
 assert(!c->acquirePartial(0,n).data&&!c->acquirePartial(1,0).data&&!c->acquirePartial(1,65537).data);
 puts("V72: 1000000 partial subresource writes and 192000000 validity checks passed");
}
