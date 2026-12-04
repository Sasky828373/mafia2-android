#include "policy.hpp"
#include <cassert>
#include <cstdio>
int main(){
    unsigned count=0;
    for(unsigned flags=0;flags<16;++flags){
        const bool enabled=flags&1,noColor=flags&2,opaque=flags&4,writes=flags&8;
        const bool expected=enabled&&(noColor||opaque)&&!writes;
        assert(m2v148::candidate(enabled,noColor,opaque,writes)==expected);
        count+=expected;
    }
    assert(count==3);
    std::puts("V148: 16 no-output gate combinations; three allowed");
}
