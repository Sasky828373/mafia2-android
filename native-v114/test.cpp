#include "descriptor_batch.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <utility>
struct Entry {unsigned pool,set,serial;};
int main(){
    std::mt19937 rng(114);
    for(unsigned t=0;t<10000;++t){
        std::vector<std::pair<unsigned,unsigned>> expected,actual;
        m2v114::DescriptorBatch<unsigned,unsigned> batch;
        unsigned calls=0;
        auto free=[&](unsigned pool,unsigned count,const unsigned* sets){
            assert(count>0 && count<=32);
            ++calls;
            for(unsigned i=0;i<count;++i)actual.emplace_back(pool,sets[i]);
        };
        for(unsigned i=0,n=rng()%257;i<n;++i){
            Entry e{static_cast<unsigned>(rng()%4),i+1,static_cast<unsigned>(rng()%20)};
            if(e.serial>10)continue;
            expected.emplace_back(e.pool,e.set);
            batch.add(e.pool,e.set,free);
        }
        batch.flush(free);
        assert(expected==actual && calls<=expected.size());
        const auto before=calls;
        batch.flush(free);
        assert(calls==before);
    }
    m2v114::DescriptorBatch<unsigned,unsigned> batch;
    unsigned calls=0,freed=0;
    auto free=[&](unsigned pool,unsigned count,const unsigned* sets){
        assert(pool==7 && count==32);
        ++calls;
        for(unsigned i=0;i<count;++i)assert(sets[i]==++freed);
    };
    for(unsigned i=1;i<=128;++i)batch.add(7,i,free);
    batch.flush(free);
    assert(calls==4 && freed==128);
    std::puts("V114: 10000 mixed-pool lifetime/order cases; same-pool 128 -> 4 calls");
}
