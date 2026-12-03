#include "shadow_gate.hpp"
#include <cassert>
#include <cstdio>
int main(){
    unsigned n=0;
    for(unsigned flags=0;flags<64;++flags){
        m2v90::ShadowGate g;
        g.record(flags&1,flags&2,flags&4,flags&8,flags&16,flags&32);
        for(unsigned draw=0;draw<4;++draw){
            assert(g.skip(draw&1,draw&2)==(flags==63 && draw==3));++n;
        }
        g.reset();assert(!g.skip(true,true));
    }
    m2v90::ShadowGate g;
    g.record(true,true,true,true,true,true);assert(g.skip(true,true));
    g.record(true,true,true,false,true,true);assert(!g.skip(true,true));
    for(unsigned w=0;w<64;++w)for(unsigned h=0;h<64;++h){
        assert(m2v90::fullViewport(0,0,w,h,w,h)==bool(w&&h));
        assert(!m2v90::fullViewport(1,0,w,h,w,h));
        assert(!m2v90::fullViewport(0,1,w,h,w,h));
        assert(!m2v90::fullViewport(0,0,w+1,h,w,h));n+=4;
    }
    std::printf("V90: %u gate/viewport cases passed\n",n);
}
