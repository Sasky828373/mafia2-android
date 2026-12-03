#include "query_guard.hpp"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    m2v91::QueryGuard guard;
    std::array<bool,128> states{};
    std::mt19937 rng(91);
    for(unsigned i=0;i<100000;++i){
        auto index=rng()%states.size();
        bool next=(rng()&1)!=0;
        guard.set(states[index],next);
        assert(guard.busy()==std::any_of(states.begin(),states.end(),[](bool x){return x;}));
        if(i%97==0){for(auto& x:states)guard.set(x,false);assert(!guard.busy());}
    }
    for(auto& x:states)guard.set(x,false);
    assert(!guard.busy());
    guard.set(states[0],true);guard.set(states[0],true);
    guard.set(states[1],true);guard.set(states[0],false);assert(guard.busy());
    guard.set(states[1],false);guard.set(states[1],false);assert(!guard.busy());
    std::puts("V91: 100000 serialized query transitions and repeated begin/end checks passed");
}
