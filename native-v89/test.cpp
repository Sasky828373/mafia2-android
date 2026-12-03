#include "shadow_budget.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <limits>
int main(){
    std::mt19937 rng(89);
    for(unsigned i=0;i<100000;++i){
        const std::size_t n=i%2?rng()%8192:rng()%(2u*1024*1024),u=rng()%(40u*1024*1024),s=rng()%(5u*1024*1024);
        const bool on=i%3!=0;
        const bool ref=n>=256&&n<=1024u*1024&&u+n<=m2v89::Total&&(n>=4096||(on&&s+n<=m2v89::Small));
        assert(m2v89::eligible(n,u,s,on)==ref);
    }
    assert(!m2v89::eligible(256,std::numeric_limits<std::size_t>::max(),0,true));
    assert(!m2v89::eligible(256,0,std::numeric_limits<std::size_t>::max(),true));
    assert(m2v89::eligible(4096,0,0,false));
    assert(!m2v89::eligible(4095,0,0,false));
    assert(m2v89::eligible(256,m2v89::Total-256,m2v89::Small-256,true));
    assert(!m2v89::eligible(256,m2v89::Total-255,0,true));
    std::puts("V89: 100000 exact admission decisions and overflow/budget boundaries passed");
}
