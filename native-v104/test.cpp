#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(104);
    constexpr std::uint32_t size=0x100000;
    for(unsigned i=0;i<100000;++i){
        const std::uint32_t base=(i%7==0)?0:((rng()&0x7fff0000u)|0x10000u);
        const std::uint32_t target=i%2?base+std::uint32_t(rng()%(size*2)):std::uint32_t(rng());
        const bool ref=base&&target>=base&&std::uint64_t(target)<std::uint64_t(base)+size;
        auto off=m2v104::importOffset(base,target,size);
        assert((off!=m2v104::invalidOffset)==ref);
        if(ref)assert(off==target-base);
    }
    std::atomic<std::uint64_t> deadline{0};unsigned clocks=0;
    auto now=[&]{++clocks;return std::uint64_t(100);};
    for(unsigned i=0;i<100000;++i){
        const auto d=std::uint64_t(rng()%200);deadline.store(d);
        assert(m2v104::traceActive(deadline,now)==(d>100));
        assert(deadline.load()==(d>100?d:0));
    }
    deadline=90;clocks=0;assert(!m2v104::traceActive(deadline,now));
    for(unsigned i=0;i<100000;++i)assert(!m2v104::traceActive(deadline,now));
    assert(clocks==1);
    deadline=90;unsigned calls=0;
    assert(m2v104::traceActive(deadline,[&]{if(++calls==1)deadline.store(200);return std::uint64_t(100);}));
    assert(deadline==200);
    std::puts("V104: 100000 offset decisions, 100000 trace states, 100000 expired-trace fast-path checks; rearm preserved");
}
