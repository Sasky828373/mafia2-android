#include "mip_rows.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <memory>
#include <random>
using m2vk::work::MipShadow;
struct Ref { uint64_t id=0; size_t n=0; bool active=false; std::array<unsigned char,128> data{}; };
int main(){
    auto c=std::make_unique<MipShadow>();
    std::array<std::array<Ref,2>,8> ref{};
    std::array<unsigned,8> next{};
    std::mt19937 rng(70);
    unsigned declined=0;
    for(unsigned i=0;i<200000;++i){
        uint64_t id=1+rng()%80;
        size_t n=1+rng()%128;
        auto& b=ref[id%8];auto& lru=next[id%8];
        unsigned op=rng()%5;
        if(op<2){
            const bool initial=op==0;
            Ref v;v.id=id;v.n=n;for(auto& x:v.data)x=static_cast<unsigned char>(rng());
            unsigned j=2;
            for(unsigned k=0;k<2;++k)if(b[k].id==id)j=k;
            if(j==2)for(unsigned k=0;k<2;++k)if(!b[k].id){j=k;break;}
            if(j==2&&initial){
                if(b[0].active&&b[1].active){assert(!c->rememberInitial(id,v.data.data(),n));++declined;continue;}
                if(b[0].active!=b[1].active)j=b[0].active?1:0;
            }
            if(j==2)j=lru;
            v.active=!initial||(b[j].id==id&&b[j].active);
            b[j]=v;lru=j^1u;
            if(initial)assert(c->rememberInitial(id,v.data.data(),n));else c->remember(id,v.data.data(),n);
        }else if(op==2){
            c->forget(id);for(auto& e:b)if(e.id==id)e=Ref{};
        }else{
            unsigned j=b[0].id==id?0u:b[1].id==id?1u:2u;
            if(j<2 && op==3)n=b[j].n;
            bool hit=j<2&&b[j].n==n;
            auto* p=c->find(id,n);assert(bool(p)==hit);
            if(hit){assert(!std::memcmp(p,b[j].data.data(),n));lru=j^1u;b[j].active=true;
                auto k=rng()%n;p[k]^=1;b[j].data[k]^=1;}
        }
    }
    c=std::make_unique<MipShadow>();
    unsigned char data[64*1024]{};data[sizeof(data)-1]=93;
    assert(c->rememberInitial(1,data,sizeof(data)));assert(c->rememberInitial(9,data,sizeof(data)));
    assert(c->find(1,sizeof(data))&&c->find(9,sizeof(data)));
    for(unsigned i=0;i<10000;++i)assert(!c->rememberInitial(17+8*i,data,sizeof(data)));
    assert(c->find(1,sizeof(data))[sizeof(data)-1]==93&&c->find(9,sizeof(data)));
    c->remember(17,data,sizeof(data));assert(c->find(17,sizeof(data))&&!c->find(1,sizeof(data)));
    c->forget(9);assert(c->rememberInitial(25,data,sizeof(data)));
    assert(!c->rememberInitial(0,data,32)&&!c->rememberInitial(1,data,0)&&!c->rememberInitial(1,data,sizeof(data)+1));
    std::printf("V70: 200000 cache reference operations passed, %u initial admissions declined, 10000 streaming evictions prevented\n",declined);
}
