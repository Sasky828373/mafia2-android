#include "reference.hpp"
#include "uniform_delta.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main() {
    std::mt19937 rng(73);
    for(unsigned i=0;i<100000;++i) {
        const std::size_t bytes=i<8193?i:1+rng()%8192, off=i%17;
        const std::size_t size=off+bytes+16;
        std::vector<std::uint8_t> shadow(size,0xa5), next, a, b, x, y;
        for(std::size_t j=off;j<off+bytes;++j)shadow[j]=std::uint8_t(j*17+i);
        next=shadow;
        if(bytes) {
            if(i%11==0)for(std::size_t j=off;j<off+bytes;++j)next[j]^=255;
            else for(unsigned k=0;k<i%71;++k)next[off+rng()%bytes]^=1;
        }
        a=shadow;b=shadow;x=shadow;y=shadow;
        const auto r=reference::uploadRegisterDeltaV37(x.data()+off,a.data()+off,next.data()+off,bytes);
        const auto v=m2vk::work::uploadRegisterDeltaV37(y.data()+off,b.data()+off,next.data()+off,bytes);
        assert(r==v&&a==next&&b==next&&x==next&&y==next);
    }
    std::puts("V73: 100000 exact before/after uniform update, byte count and guard cases passed");
}
