#include "query_cache.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <unordered_map>
int main(){
    m2v118::QueryCache<unsigned> cache;
    std::unordered_map<std::uint32_t,unsigned> backing;
    std::mt19937 rng(118);
    for(unsigned i=0;i<200000;++i){
        std::uint32_t key=(rng()%512)*16;
        if(i%5==0){
            cache.forget(key);
            backing.erase(key);
            assert(!cache.find(key));
        }else{
            auto& v=cache.get(backing,key);
            assert(&v==&backing.at(key));
            v=i;
            assert(cache.find(key)==&v);
        }
        if(i%37==0)backing.reserve(backing.size()+64);
        if(i%11==0){
            auto other=std::uint32_t((rng()%512)*16);
            if(auto* hit=cache.find(other))assert(hit==&backing.at(other));
        }
    }
    std::unordered_map<std::uint32_t,unsigned> second;
    m2v118::QueryCache<unsigned> fresh;
    auto& a=fresh.get(second,16);a=42;
    fresh.get(second,32)=24;
    fresh.forget(32);second.erase(32);
    assert(fresh.find(16)==&a && a==42);
    std::puts("V118: 200000 cache lifetime operations and unrelated erase retention passed");
}
