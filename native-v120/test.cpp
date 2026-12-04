#include "dispatch.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(120);
    unsigned modeReads=0,traceReads=0;
    for(unsigned i=0;i<200000;++i){
        const int mode=int(rng()%2);
        const bool armed=(rng()%2)!=0;
        const auto read=[&]{++modeReads;return mode;};
        const auto trace=[&]{++traceReads;return armed;};
        auto q=m2v120::diagnosticMode<true>(read);
        auto qm=modeReads,qt=traceReads;
        assert(q==0 && m2v120::fastAllowed<true>(q,trace));
        assert(modeReads==qm && traceReads==qt);
        auto normal=m2v120::diagnosticMode<false>(read);
        assert(normal==mode && modeReads==qm+1);
        assert(m2v120::fastAllowed<false>(normal,trace)==(!mode&&!armed));
        assert(traceReads==qt+unsigned(!mode));
    }
    assert(modeReads==200000);
    std::printf("V120: 200000 dispatch policy cases; quiet diagnostic mode/trace reads zero; desktop trace reads %u\n",traceReads);
}
