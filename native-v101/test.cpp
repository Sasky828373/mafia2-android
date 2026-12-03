#include "work.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <limits>
int main(){
    std::mt19937 rng(101);unsigned calls=0;
    auto gain=[&](int32_t v){++calls;return v<=-10000?0.0f:std::pow(10.0f,float(v)/2000.0f);};
    m2v101::GainCache cache;
    for(unsigned i=0;i<100000;++i){
        int32_t v=-int(rng()%10001),p=int(rng()%20001)-10000;
        const float g=gain(v);const m2v101::Gains ref{g*(p>0?gain(-p):1.f),g*(p<0?gain(p):1.f)};
        auto a=cache.get(v,p,true,gain),b=cache.get(v,p,true,gain);
        assert(!std::memcmp(&a,&ref,sizeof a)&&!std::memcmp(&b,&ref,sizeof b));
        float w[32],x[16];for(auto& y:w)y=float(int(rng()%200001)-100000)/333.f;for(auto& y:x)y=float(int(rng()%200001)-100000)/777.f;
        float f=0,r=0;for(int k=0;k<16;k+=2)f+=w[k]*x[k]-w[k+1]*x[k+1];
        r-=w[15]*x[0];for(int k=1;k<16;++k)r-=w[15-k]*x[k];
        const float ff=m2v101::forward(w,x),rr=m2v101::backward(w+14,x);
        assert(!std::memcmp(&f,&ff,4)&&!std::memcmp(&r,&rr,4));
    }
    cache={};calls=0;for(unsigned i=0;i<100000;++i)cache.get(-500,1000,true,gain);assert(calls==2);
    cache.get(-500,1000,false,gain);assert(calls==4);
    std::puts("V101: 100000 exact gain and forward/backward synthesis cases; 100000 repeated gains -> 2 gain calls");
}
