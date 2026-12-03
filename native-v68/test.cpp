#include "v68_rect.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
using namespace m2vk::work;
int main(){
    std::mt19937 rng(68);
    unsigned cases=0;
    for(unsigned i=0;i<50000;++i){
        const std::size_t bytes=4u<<(i%3),cols=1+rng()%96,rows=1+rng()%96,pitch=cols*bytes,off=i%17;
        std::vector<unsigned char> a(off+pitch*rows),b;
        for(auto& c:a)c=static_cast<unsigned char>(rng());
        b=a;
        for(unsigned j=0;j<i%15;++j)b[off+rng()%(pitch*rows)]^=1;
        if(i%31==0)for(std::size_t j=off;j<b.size();++j)b[j]^=255;
        if(i%37==0)b=a;
        const auto r=scanRect(a.data()+off,b.data()+off,cols,rows,bytes);
        std::size_t l=cols,t=rows,right=0,bottom=0;
        for(std::size_t y=0;y<rows;++y)for(std::size_t x=0;x<cols;++x)
            if(std::memcmp(a.data()+off+y*pitch+x*bytes,b.data()+off+y*pitch+x*bytes,bytes)){
                l=std::min(l,x);t=std::min(t,y);right=std::max(right,x+1);bottom=std::max(bottom,y+1);
            }
        if(l==cols)assert(!r.width&&!r.height);
        else {
            assert(r.x==l&&r.y==t&&r.width==right-l&&r.height==bottom-t);
            for(std::size_t y=r.y;y<r.y+r.height;++y)
                std::memcpy(a.data()+off+y*pitch+r.x*bytes,b.data()+off+y*pitch+r.x*bytes,r.width*bytes);
        }
        assert(a==b);++cases;
    }
    assert(!scanRect(nullptr,nullptr,0,10,4).width);
    assert(!scanRect(nullptr,nullptr,10,0,4).height);
    std::printf("V68: %u exact rectangle and reconstruction cases passed\n",cases);
}
