#include "policy.hpp"
#include <cassert>
#include <cstdio>
int main() {
    for(unsigned flags=0;flags<8;++flags) {
        const bool explicitMode=(flags&1)!=0;
        const bool performanceMode=(flags&2)!=0;
        const bool reference=(flags&4)!=0;
        assert(m2v147::enableReadDepth(explicitMode,performanceMode,reference)==
               (!reference && (explicitMode || performanceMode)));
    }
    assert(m2v147::enableReadDepth(false,true,false));
    assert(!m2v147::enableReadDepth(false,false,false));
    assert(!m2v147::enableReadDepth(true,true,true));
    std::puts("V147: eight reference/baseline/performance gate combinations OK");
}
