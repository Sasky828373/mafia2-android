#ifdef M2V110_TEST_INTEGRATED
#include "v40_cull.h"
#else
#include "cull_tail.hpp"
#endif
#include <cassert>
#include <cstdio>
#include <random>
#include <limits>
#include <cstring>
template<bool Reverse>
m2v110::Masks reference(const float* c,const float* e,const float* p){
    m2v110::Masks out{};
    for(unsigned j=0;j<2;++j,p+=4){
        float t[4],u[4];
        for(unsigned k=0;k<4;++k){t[k]=m2v110::absBits(p[k])*e[k];u[k]=p[k]*c[k];}
        float r=Reverse?(t[3]+t[2])+(t[1]+t[0]):(t[2]+t[3])+(t[0]+t[1]);
        float d=Reverse?(u[3]+u[2])+(u[1]+u[0]):(u[2]+u[3])+(u[0]+u[1]);
        if(0.f<=d+r)out.inside|=1u<<j;
        if(0.f<r-d)out.cross|=1u<<j;
    }
    return out;
}
int main(){
    std::mt19937 rng(110);
    auto value=[&]{
        switch(rng()%13){
            case 0:return 0.f;case 1:return -0.f;
            case 2:return std::numeric_limits<float>::quiet_NaN();
            case 3:return std::numeric_limits<float>::infinity();
            case 4:return -std::numeric_limits<float>::infinity();
            default:{std::uint32_t bits=rng();float f;std::memcpy(&f,&bits,4);return f;}
        }
    };
    for(unsigned n=0;n<100000;++n){
        float c[4],e[4],p[8];
        for(unsigned i=0;i<3;++i){c[i]=value();e[i]=value();}
        c[3]=1.f;e[3]=0.f;
        for(auto& f:p)f=value();
        auto a=reference<false>(c,e,p),b=m2v110::two<false>(c,e,p);
        assert(a.inside==b.inside&&a.cross==b.cross);
        a=reference<true>(c,e,p);b=m2v110::two<true>(c,e,p);
        assert(a.inside==b.inside&&a.cross==b.cross);
    }
    std::puts("V110: 200000 exact two-plane predicate cases including NaNs and signed zero");
#ifdef M2V110_TEST_INTEGRATED
    for(unsigned n=0;n<20000;++n){
        float mn[4],mx[4],planes[128];
        for(auto& x:mn)x=value();
        for(auto& x:mx)x=value();
        for(auto& x:planes)x=value();
        const unsigned count=n%33;
        const std::uint32_t mask=count==32?UINT32_MAX:count?((1u<<count)-1):0u;
        std::uint32_t ref=0,actual=0;
        const auto a=M2CullBox(mn,mx,planes,mask,&ref);
        const auto b=V40CullBox(mn,mx,planes,mask,&actual);
        assert(a==b&&ref==actual);
        assert(M2CullBoxAll(mn,mx,planes,count)==V40CullBoxAll(mn,mx,planes,count));
    }
    std::puts("V110: 40000 integrated culling comparisons (0-32 planes)");
#endif

}
