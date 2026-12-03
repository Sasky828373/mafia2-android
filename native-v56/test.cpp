#include "rect.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
int main() {
    std::mt19937 rng(56);
    for(unsigned i=0;i<50000;++i) {
        const std::size_t w=1+rng()%96,h=1+rng()%96,pitch=w*4;
        std::vector<unsigned char> original(pitch*h),next;
        for(auto& c:original)c=static_cast<unsigned char>(rng());
        next=original;
        for(unsigned j=0,n=i%17;j<n;++j)next[rng()%next.size()]^=1;
        if(i%19==0)for(auto& c:next)c^=255;
        const auto rect=m2vk::work::changedRect4(original.data(),next.data(),w,h);
        std::size_t l=w,t=h,r=0,b=0;
        for(std::size_t y=0;y<h;++y)for(std::size_t x=0;x<w;++x)
            if(std::memcmp(original.data()+y*pitch+x*4,next.data()+y*pitch+x*4,4)) {
                l=std::min(l,x);r=std::max(r,x+1);t=std::min(t,y);b=std::max(b,y+1);
            }
        if(l==w)assert(!rect.width&&!rect.height);
        else {
            assert(rect.x==l&&rect.y==t&&rect.width==r-l&&rect.height==b-t);
            const auto offset=rect.y*pitch+rect.x*4,rowBytes=rect.width*4;
            std::vector<unsigned char> stage(rowBytes*rect.height+16,0xA5);
            m2vk::work::copyRows(stage.data()+8,rowBytes,next.data()+offset,pitch,rowBytes,rect.height);
            m2vk::work::copyRows(original.data()+offset,pitch,stage.data()+8,rowBytes,rowBytes,rect.height);
            for(unsigned k=0;k<8;++k)assert(stage[k]==0xA5&&stage[stage.size()-1-k]==0xA5);
        }
        assert(original==next);
    }
    std::puts("V56: 50000 exact rectangle, packed staging and guard-byte cases passed");
}
