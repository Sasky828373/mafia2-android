#include "coverage.hpp"
#include <cassert>
#include <cstdio>
#include <random>
struct R { struct {int x,y;} offset; struct {unsigned width,height;} extent; };
struct E {R from,to; bool valid;};
int main(){
    const R request{{0,0},{8,4}},source{{3,2},{8,4}};
    const auto eligible=[](const E& e){return e.valid;};
    std::array<E,4> h{};
    h[0]={{{3,2},{4,4}},{{0,0},{4,4}},true};
    h[1]={{{7,2},{4,4}},{{4,0},{4,4}},true};
    assert(m2v136::covered(source,request,h,eligible));
    h[1].valid=false;
    assert(!m2v136::covered(source,request,h,eligible));
    h[1].valid=true; ++h[1].from.offset.x;
    assert(!m2v136::covered(source,request,h,eligible));
    h[1]={{{6,2},{4,4}},{{3,0},{4,4}},true};
    assert(!m2v136::covered(source,request,h,eligible));
    std::mt19937 rng(136);
    for(unsigned i=0;i<100000;++i){
        for(auto& e:h){
            int x=int(rng()%12)-2,y=int(rng()%8)-2;
            unsigned w=1+rng()%8, ht=1+rng()%4;
            e={{{x+3,y+2},{w,ht}},{{x,y},{w,ht}},bool(rng()%2)};
            if(rng()%4==0)++e.from.offset.x;
        }
        if(i%5==0){
            h={};
            const unsigned cut=1+rng()%7;
            h[0]={{{3,2},{cut,4}},{{0,0},{cut,4}},true};
            h[1]={{{3+int(cut),2},{8-cut,4}},{{int(cut),0},{8-cut,4}},true};
        }
        bool ref=true;
        for(int y=0;y<4;++y)for(int x=0;x<8;++x){
            bool hit=false;
            for(const auto& e:h)if(e.valid && e.from.offset.x-e.to.offset.x==3 &&
                 e.from.offset.y-e.to.offset.y==2 &&
                 x>=e.to.offset.x && x<e.to.offset.x+int(e.to.extent.width) &&
                 y>=e.to.offset.y && y<e.to.offset.y+int(e.to.extent.height))hit=true;
            ref &= hit;
        }
        const bool got=m2v136::covered(source,request,h,eligible);
        assert(!got || ref); // conservative rejection of overlapping history is permitted
        if(i%5==0)assert(got);
    }
    std::puts("V136: 100000 union proof cases passed");
}
