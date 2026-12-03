#include "blocks.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main() {
    std::mt19937 rng(57);
    for(unsigned i=0;i<50000;++i) {
        const std::size_t w=1+rng()%129,h=1+rng()%129,bytes=i%2?8:16;
        const auto cols=(w+3)/4,rows=(h+3)/4,pitch=cols*bytes;
        std::vector<unsigned char> original(pitch*rows),next;
        for(auto& c:original)c=static_cast<unsigned char>(rng());
        next=original;
        for(unsigned j=0;j<i%13;++j)next[rng()%next.size()]^=1;
        if(i%29==0)for(auto& c:next)c^=255;
        const auto r=m2vk::work::changedBlocks(original.data(),next.data(),cols,rows,bytes);
        std::size_t l=cols,t=rows,right=0,bottom=0;
        for(std::size_t y=0;y<rows;++y)for(std::size_t x=0;x<cols;++x)
            if(std::memcmp(original.data()+y*pitch+x*bytes,next.data()+y*pitch+x*bytes,bytes)) {
                l=std::min(l,x);t=std::min(t,y);right=std::max(right,x+1);bottom=std::max(bottom,y+1);
            }
        if(l==cols)assert(!r.width&&!r.height);
        else {
            assert(r.x==l&&r.y==t&&r.width==right-l&&r.height==bottom-t);
            const auto v=m2vk::work::texelRect(r,w,h,4);
            assert(v.x%4==0&&v.y%4==0&&v.x+v.width<=w&&v.y+v.height<=h);
            assert(v.width%4==0||v.x+v.width==w);
            assert(v.height%4==0||v.y+v.height==h);
            assert((v.width+3)/4==r.width&&(v.height+3)/4==r.height);
            for(std::size_t y=r.y;y<r.y+r.height;++y)
                std::memcpy(original.data()+y*pitch+r.x*bytes,next.data()+y*pitch+r.x*bytes,r.width*bytes);
        }
        assert(original==next);
    }
    std::puts("V57: 50000 compressed-block, partial-edge and exact reconstruction cases passed");
}
