#include "lookup.hpp"
#include <array>
#include <atomic>
#include <cassert>
#include <cstdio>
#include <random>
#include <unordered_map>
int main(){
    using Slot=std::atomic<int>;
    std::array<Slot,64> a{},b{};
    m2v95::StableChunkCache<Slot> cache;
    int owner=0,other=0;unsigned loads=0;
    auto load=[&](unsigned i)->Slot*{++loads;return i==0?a.data():i==1?b.data():nullptr;};
    std::mt19937 rng(95);
    for(unsigned i=0;i<100000;++i){
        unsigned n=rng()%128,v=rng();auto* expected=n<64?a.data():b.data();
        expected[n%64].store(int(v),std::memory_order_release);
        auto* p=cache.get(&owner,n/64,load);
        assert(p==expected && p[n%64].load(std::memory_order_acquire)==int(v));
    }
    assert(!cache.get(&owner,2,load));
    assert(cache.get(&other,0,load)==a.data());
    loads=0;for(unsigned i=0;i<100000;++i)assert(cache.get(&other,0,load)==a.data());assert(loads==0);
    struct Binding{unsigned handle=0;};
    using Key=std::array<unsigned,4>;
    m2v95::PipelinePair<Key,Binding> pair;
    auto resolve=[&](unsigned id){Key k{id,4,8,16};if(auto* p=pair.find(k))return p->handle;pair.remember(k,{id+1});return id+1;};
    for(unsigned i=0;i<100000;++i){unsigned id=rng()%32;assert(resolve(id)==id+1);}
    pair={};assert(resolve(1)==2 && resolve(2)==3);
    for(unsigned i=0;i<100000;++i){Key k{1+i%2,4,8,16};auto* p=pair.find(k);assert(p && p->handle==2+i%2);}
    std::puts("V95: 100000 live slot checks, 100000 randomized pipeline lookups, 100000 alternating pipeline hits; zero repeated chunk loads");
}
