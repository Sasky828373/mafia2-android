#include "policy.hpp"
#include <cassert>
#include <cstdio>
int main(){
    using namespace m2v144;
    for(unsigned flags=0;flags<64;++flags){
        const bool a=flags&1,r=flags&2,b=flags&4,d=flags&8,x=flags&16,y=flags&32;
        const bool c=a&&!r&&!b&&!d;
        assert(candidate(a,r,b,d)==c);
        assert(batch(a,r,b,d,x,y)==(!r&&!y&&(x||c)));
        assert(performanceShader(a,r,b,d,x,y)==(!r&&(y||(!x&&c))));
    }
    assert(candidate(true,false,false,false));
    assert(!candidate(true,false,true,false));
    assert(!batch(true,false,false,false,true,true));
    assert(!performanceShader(true,true,false,false,true,true));
    std::puts("V144: 64 policy combinations, baseline, reference and overwrite exclusions");
}
