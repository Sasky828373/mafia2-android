#include "copy_proof.hpp"
#include <cassert>
#include <cstdio>
#include <random>
struct Rect {struct {int x,y;} offset;struct {unsigned width,height;} extent;};
int main(){
    std::mt19937 rng(135);
    unsigned hits=0;
    for(unsigned i=0;i<200000;++i){
        auto r=[&](){return Rect{{int(rng()%16),int(rng()%16)},{1u+unsigned(rng()%8u),1u+unsigned(rng()%8u)}};};
        auto a=r(),b=r(),c=r(),d=r();
        if(i%3==0){
            b.extent=a.extent;
            c=a;d=b;
            if(c.extent.width>1){++c.offset.x;++d.offset.x;--c.extent.width;--d.extent.width;}
        }
        bool ref=a.extent.width==b.extent.width && a.extent.height==b.extent.height &&
            c.extent.width==d.extent.width && c.extent.height==d.extent.height;
        if(ref)for(unsigned y=0;y<c.extent.height;++y)for(unsigned x=0;x<c.extent.width;++x){
            int sx=c.offset.x+int(x),sy=c.offset.y+int(y);
            int dx=d.offset.x+int(x),dy=d.offset.y+int(y);
            if(sx<a.offset.x||sy<a.offset.y||sx>=a.offset.x+int(a.extent.width)||
               sy>=a.offset.y+int(a.extent.height)||dx!=sx-a.offset.x+b.offset.x||
               dy!=sy-a.offset.y+b.offset.y)ref=false;
        }
        bool v=m2v135::covered(a,b,c,d);
        assert(v==ref);
        hits+=v;
        assert(v==m2v135::covered(b,a,d,c));
    }
    assert(hits>1000);
    std::puts("V135: 200000 exact texel-coordinate containment/reverse comparisons passed");
}
