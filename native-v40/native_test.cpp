#include "v40_fp.h"
#include "v40_cull.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
static unsigned reference(double a,double b) {
    return (a!=a || b!=b)?7u:a<b?1u:a==b?4u:0u;
}
int main() {
    std::mt19937_64 rng(4017);
    const double values[]={-INFINITY,-1.0,-0.0,0.0,1.0,INFINITY,
        std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::denorm_min()};
    for(double a:values)for(double b:values) {
        auto f=V40Condition(a,b);
        assert(f==reference(a,b));
        assert(V40StatusBits(f)==(f==7?0x4500:f==4?0x4000:f==1?0x100:0));
    }
    for(unsigned i=0;i<200000;++i) {
        uint64_t aa=rng(),bb=rng();
        double a,b; std::memcpy(&a,&aa,8); std::memcpy(&b,&bb,8);
        assert(V40Condition(a,b)==reference(a,b));
    }
    for(unsigned i=0;i<100000;++i) {
        float mn[4],mx[4],planes[128];
        for(unsigned j=0;j<4;++j) {
            mn[j]=float(int(rng()%2048)-1024)*0.125f;
            mx[j]=mn[j]+float(rng()%1024)*0.125f;
        }
        for(auto& p:planes)p=float(int(rng()%4096)-2048)*0.0625f;
        if(i%11==0)planes[rng()%128]=std::numeric_limits<float>::quiet_NaN();
        if(i%13==0)planes[rng()%128]=INFINITY;
        if(i%17==0)mn[rng()%3]=-0.0f;
        if(i%23==0)mx[rng()%3]=std::numeric_limits<float>::denorm_min();
        uint32_t mask=static_cast<uint32_t>(rng());
        if(i%4==0)mask>>=i%32;
        uint32_t x=0,y=0;
        assert(M2CullBox(mn,mx,planes,mask,&x)==V40CullBox(mn,mx,planes,mask,&y));
        assert(x==y);
        int n=int(rng()%35)-2;
        assert(M2CullBoxAll(mn,mx,planes,n)==V40CullBoxAll(mn,mx,planes,n));
    }
    // Every highest set bit and every possible tail length, including
    // sparse masks whose zero interior bits still count in the guest.
    for(unsigned i=0;i<2048;++i) {
        float mn[4]={-1,-1,-1,0},mx[4]={1,1,1,0},planes[128];
        for(auto& p:planes)p=float(int(rng()%4096)-2048)*0.0625f;
        if(i%7==0)planes[rng()%128]=std::numeric_limits<float>::quiet_NaN();
        if(i%11==0)planes[rng()%128]=INFINITY;
        for(unsigned b=0;b<32;++b) {
            const uint32_t high=uint32_t(1)<<b;
            const uint32_t mask=high|(uint32_t(rng())&(high-1));
            uint32_t x=0,y=0;
            assert(M2CullBox(mn,mx,planes,mask,&x)==V40CullBox(mn,mx,planes,mask,&y));
            assert(x==y);
            assert(M2CullBoxAll(mn,mx,planes,int(b+1))==V40CullBoxAll(mn,mx,planes,int(b+1)));
        }
        uint32_t x=0,y=0;
        assert(M2CullBox(mn,mx,planes,0,&x)==V40CullBox(mn,mx,planes,0,&y)&&x==y);
    }
    std::puts("V63: 65536 high-bit/tail comparisons and 2048 empty masks passed");
#if defined(__aarch64__)
    std::puts("V40 ARM64 FCMP/NEON: 300064 exact comparison/culling cases passed");
#else
    std::puts("V40 portable reference: 300064 comparison/culling cases passed");
#endif
}
