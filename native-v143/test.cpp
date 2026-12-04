#include "pool_batch.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <map>
#include <vector>
int main(){
    std::mt19937 rng(143);
    for(unsigned t=0;t<10000;++t){
        std::map<unsigned,std::vector<unsigned>> expected,actual;
        m2v143::PoolBatch<unsigned,unsigned> batch;
        unsigned calls=0,total=0;
        auto free=[&](unsigned pool,unsigned count,const unsigned* sets){
            assert(count && count<=32);
            ++calls;
            for(unsigned i=0;i<count;++i)actual[pool].push_back(sets[i]);
        };
        for(unsigned i=0,n=rng()%513;i<n;++i){
            unsigned pool=rng()%9;
            if(rng()%3==0)continue; // uncompleted items stay outside the batch
            expected[pool].push_back(i+1);++total;
            batch.add(pool,i+1,free);
        }
        batch.flush(free);
        assert(expected==actual && calls<=total);
        auto before=calls;
        batch.flush(free);assert(calls==before);
    }
    m2v143::PoolBatch<unsigned,unsigned> batch;
    std::array<unsigned,4> count{};
    unsigned calls=0;
    auto free=[&](unsigned p,unsigned n,const unsigned* sets){
        assert(p<4 && n==32);++calls;
        for(unsigned i=0;i<n;++i)assert(sets[i]==p+4*count[p]++);
    };
    for(unsigned i=0;i<128;++i)batch.add(i%4,i,free);
    batch.flush(free);
    assert(calls==4);
    for(auto n:count)assert(n==32);
    std::puts("V143: 10000 mixed-pool tests; alternating 128 sets / 4 pools -> 4 releases");
}
