#include "mip_rows.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <array>
#include <memory>
using m2vk::work::MipShadow;
struct Ref { uint64_t id=0; size_t n=0; std::array<unsigned char,128> data{}; };
int main(){
    auto c=std::make_unique<MipShadow>();
    std::array<std::array<Ref,2>,8> ref{};
    std::array<unsigned,8> next{};
    std::mt19937 rng(69);
    for(unsigned i=0;i<200000;++i){
        uint64_t id=1+rng()%80;
        size_t n=1+rng()%128;
        auto& b=ref[id%8];auto& lru=next[id%8];
        unsigned op=rng()%4;
        if(op==0){
            Ref v;v.id=id;v.n=n;for(auto& x:v.data)x=static_cast<unsigned char>(rng());
            unsigned j=b[0].id==id?0u:b[1].id==id?1u:!b[0].id?0u:!b[1].id?1u:lru;
            b[j]=v;lru=j^1u;c->remember(id,v.data.data(),n);
        }else if(op==1){
            c->forget(id);for(auto& e:b)if(e.id==id)e.id=0;
        }else{
            unsigned j=b[0].id==id?0u:b[1].id==id?1u:2u;
            if(j<2 && op==2)n=b[j].n;
            bool hit=j<2&&b[j].n==n;
            auto* p=c->find(id,n);assert(bool(p)==hit);
            if(hit){assert(!std::memcmp(p,b[j].data.data(),n));lru=j^1u;
                auto k=rng()%n;p[k]^=1;b[j].data[k]^=1;}
        }
    }
    c=std::make_unique<MipShadow>();
    unsigned char data[64*1024]{};data[sizeof(data)-1]=93;
    c->remember(1,data,sizeof(data));c->remember(17,data,sizeof(data));
    unsigned hits=0;for(unsigned i=0;i<10000;++i){auto* p=c->find(i%2?17:1,sizeof(data));assert(p&&p[sizeof(data)-1]==93);++hits;}
    c->find(1,sizeof(data));c->remember(9,data,sizeof(data));
    assert(c->find(1,sizeof(data))&&!c->find(17,sizeof(data))&&c->find(9,sizeof(data)));
    c->remember(1,data,32);assert(!c->find(1,sizeof(data))&&c->find(1,32));
    c->forget(1);assert(!c->find(1,32));
    c->remember(0,data,32);c->remember(1,data,0);c->remember(1,data,sizeof(data)+1);
    assert(!c->find(0,32)&&!c->find(1,0)&&!c->find(1,sizeof(data)+1));
    std::printf("V69: 200000 cache reference operations passed; %u/10000 alternating colliding-ID hits after warmup\n",hits);
}
