#include "pool_budget.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
struct Pool {m2v115::Cost used;};
int main(){
    using namespace m2v115;
    std::mt19937 rng(115);
    for(unsigned t=0;t<100000;++t){
        std::vector<Pool> pools(1+rng()%16);
        for(auto& p:pools)p.used={rng()%2300u,rng()%9000u,rng()%2300u};
        const auto request=t%2?uniform():texture(1+rng()%16);
        std::vector<std::size_t> expected,actual;
        for(std::size_t i=pools.size();i>0;--i)if(fits(pools[i-1].used,request))expected.push_back(i-1);
        for(std::size_t i=pools.size();i>0;--i)if(!fits(pools[i-1].used,request))expected.push_back(i-1);
        assert(!choose(pools,request,[&](std::size_t i){actual.push_back(i);return false;}));
        assert(actual==expected);
        const auto target=rng()%pools.size();
        const auto before=pools[target].used;
        assert(choose(pools,request,[&](std::size_t i){if(i!=target)return false;pools[i].used.add(request);return true;}));
        assert(pools[target].used.contains(request));
        pools[target].used.remove(request);
        assert(pools[target].used.sets==before.sets && pools[target].used.samplers==before.samplers && pools[target].used.uniforms==before.uniforms);
    }
    std::vector<Pool> p(9,Pool{limits});
    p.front().used={};
    unsigned attempts=0;
    assert(choose(p,uniform(),[&](std::size_t i){++attempts;return i==0;}));
    assert(attempts==1);
    // Fallback must still reach a driver accepting nominal overallocation.
    p.front().used=limits;
    attempts=0;
    assert(choose(p,uniform(),[&](std::size_t i){++attempts;return i==8;}));
    assert(attempts==1);
    Cost usage{};
    for(unsigned i=0;i<1024;++i){assert(fits(usage,uniform()));usage.add(uniform());}
    assert(!fits(usage,uniform()) && fits(usage,texture(1)));
    usage.remove(uniform());assert(fits(usage,uniform()));
    std::puts("V115: 100000 randomized pool accounting/order cases; 9 -> 1 attempts in capacity test");
}
