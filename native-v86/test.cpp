#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
#include <random>
struct Rect {int left,top,right,bottom;};
int main(){
    std::mt19937 rng(86);
    for(unsigned i=0;i<100000;++i){
        const std::uint32_t w=1+rng()%8192,h=1+rng()%8192;
        Rect r{0,0,int(w),int(h)};
        if(i%5==1)r.left=-1;
        if(i%5==2)r.top=1;
        if(i%5==3)--r.right;
        if(i%5==4)++r.bottom;
        assert(m2v86::fullRect(&r,w,h)==(i%5==0));
        assert(m2v86::fullRect<Rect>(nullptr,w,h));
        const std::size_t size=rng()%(32u*1024*1024),used=rng()%(128u*1024*1024);
        assert(m2v86::geometryFits(size,used)==(size!=0 && size<=16u*1024*1024 && size+used<=96u*1024*1024));
    }
    assert(!m2v86::geometryFits(1,std::numeric_limits<std::size_t>::max()));
    assert(!m2v86::geometryFits(0,0));
    assert(m2v86::geometryFits(16u*1024*1024,80u*1024*1024));
    assert(!m2v86::geometryFits(16u*1024*1024,80u*1024*1024+1));
    assert(!m2v86::fullRect<Rect>(nullptr,0,1));
    std::puts("V86: 100000 randomized rectangle and budget cases passed");
}
