#include "aspect_store.hpp"
#include <cassert>
#include <cstdio>
int main(){
    unsigned extra=0;
    for(unsigned b=0;b<128;++b) {
        bool eligible=b&1,packed=b&2,withStencil=b&4,keepDepth=b&8,
             keepStencil=b&16,depthWritten=b&32,stencilWritten=b&64;
        auto s=m2v126::select(eligible,packed,withStencil,keepDepth,keepStencil,depthWritten,stencilWritten);
        const bool base=eligible&&keepDepth&&(!packed||keepStencil)&&!depthWritten&&!stencilWritten;
        if(base)assert(s.depth&&s.stencil==(packed&&withStencil));
        if(s.depth)assert(eligible&&keepDepth&&!depthWritten);
        if(s.stencil)assert(eligible&&packed&&withStencil&&keepStencil&&!stencilWritten);
        if(depthWritten||stencilWritten) {
            const bool mixed=eligible&&packed&&withStencil&&keepDepth&&keepStencil;
            assert(s.depth==(mixed&&!depthWritten));
            assert(s.stencil==(mixed&&!stencilWritten));
            extra+=s.depth||s.stencil;
        }
        if(!base&&!depthWritten&&!stencilWritten)assert(!s.depth&&!s.stencil);
    }
    assert(extra==2);
    std::puts("V126: 128 aspect combinations, old V33 cases preserved, two new mixed-write cases");
}
