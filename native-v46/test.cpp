#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main() {
    uint32_t classes[40]; int n=0;
    for(uint32_t s=32;s<=512;s+=32)classes[n++]=s;
    for(uint32_t s=768;s<=65536 && n<40;s+=s/2)classes[n++]=s;
    while(n<40)classes[n++]=UINT32_MAX;
    auto reference=[&](uint32_t t){for(int i=0;i<40;++i)if(classes[i]!=UINT32_MAX&&t<=classes[i])return i;return -1;};
    for(uint32_t t=0;t<=100000;++t)assert(m2v46::sizeClass(classes,40,t)==reference(t));
    std::mt19937 rng(46);
    for(unsigned i=0;i<100000;++i) {
        uint32_t t=rng(),p=0;assert(m2v46::sizeClass(classes,40,t)==reference(t));
        uint64_t ref=(uint64_t(t?t:1)+65535)&~65535ull;
        assert(m2v46::roundPages(t,65536,p)==(ref<=UINT32_MAX));
        if(ref<=UINT32_MAX)assert(p==ref);
        uint32_t x=rng(),y=rng(),z=rng(),mask=rng()&255,active=mask,bucket=rng();
        const uint32_t base=m2v46::childBase(x,y,z);
        for(unsigned b=0;b<8;++b)if(mask&(1u<<b)) {
            assert(active && m2v46::takeChild(active)==b);
            uint32_t cx=2*x+(b&1),cy=2*y+((b>>1)&1),cz=2*z+(b>>2);
            assert(((base+m2v46::childOffsets[b])&bucket)==((cz*m2v46::Z+cx*m2v46::X+cy*m2v46::Y)&bucket));
        }
        assert(active==0);
    }
    for(uint32_t t:{0u,1u,65535u,65536u,65537u,0xffff0000u,0xffff0001u,UINT32_MAX}) {
        uint32_t p=0;uint64_t ref=(uint64_t(t?t:1)+65535)&~65535ull;
        assert(m2v46::roundPages(t,65536,p)==(ref<=UINT32_MAX));
        if(ref<=UINT32_MAX)assert(p==ref);
    }
    std::puts("V46: exhaustive small class lookup, 100000 randomized class/page/hash cases and page edge cases passed");
}
