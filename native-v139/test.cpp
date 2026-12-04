#include "pcm_block.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <limits>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(139);
    std::uint32_t at=0;
    assert(!m2v139::interior(0,4,8,4,2,at));
    assert(!m2v139::interior(0.5,4,16,4,2,at));
    assert(!m2v139::interior(0,3.5,16,4,2,at));
    assert(!m2v139::interior(std::numeric_limits<double>::quiet_NaN(),4,16,4,2,at));
    assert(!m2v139::interior(4294967290.0,4,4294967295u,4,2,at));
    assert(m2v139::interior(4294967280.0,4,4294967295u,4,2,at));
    unsigned hits=0;
    for(unsigned i=0;i<100000;++i){
        const unsigned bytes=1+rng()%65536, width=1u<<(rng()%4);
        const int frames=1+int(rng()%128);
        double pos=double(rng()%bytes),step=double(width);
        if(i%3==0)pos+=0.5;
        if(i%5==0)step*=0.75;
        auto before=pos,reference=pos;
        std::array<float,256> a{},b{};
        auto sample=[](float* out,std::uint32_t off){
            out[0]+=float(off%65536)/32768.0f;
            out[1]-=float(off%32768)/32768.0f;
        };
        bool got=m2v139::mixInterior(a.data(),frames,pos,step,bytes,width,sample);
        if(!got){assert(pos==before && a[0]==0);continue;}
        ++hits;
        for(int j=0;j<frames;++j){
            sample(b.data()+2*j,static_cast<std::uint32_t>(reference));
            reference+=step;
            assert(reference<bytes);
        }
        assert(a==b && pos==reference);
    }
    assert(hits>10000);
    std::puts("V139: 100000 exact PCM cursor and sample cases passed");
}
