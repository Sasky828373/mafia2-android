#pragma once
#include <cstdint>
#include <cstddef>
#include <initializer_list>
namespace m2v115 {
struct Cost {
    std::uint64_t sets=0,samplers=0,uniforms=0;
    constexpr void add(Cost c){sets+=c.sets;samplers+=c.samplers;uniforms+=c.uniforms;}
    constexpr bool contains(Cost c)const{return sets>=c.sets&&samplers>=c.samplers&&uniforms>=c.uniforms;}
    constexpr void remove(Cost c){sets-=c.sets;samplers-=c.samplers;uniforms-=c.uniforms;}
};
constexpr Cost limits{2048,8192,2048};
constexpr Cost texture(unsigned samplers){return {1,samplers,0};}
constexpr Cost uniform(){return {1,0,2};}
constexpr bool fits(Cost used,Cost request){
    return limits.contains(used) &&
        limits.sets-used.sets>=request.sets &&
        limits.samplers-used.samplers>=request.samplers &&
        limits.uniforms-used.uniforms>=request.uniforms;
}
// Try pools within declared budgets first, newest to oldest; retain a
// second pass for drivers which can overallocate nominal pool capacities.
// Every pool is attempted at most once if its accounting is unchanged.
template<class Pools,class Attempt>
bool choose(const Pools& pools,Cost request,Attempt attempt){
    for(bool within:{true,false})
        for(std::size_t i=pools.size();i>0;--i)
            if(fits(pools[i-1].used,request)==within && attempt(i-1))return true;
    return false;
}
}
