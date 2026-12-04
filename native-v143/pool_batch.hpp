#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace m2v143 {
// Only independent pools and already-completed resources qualify.
// Preserve ordering within each pool. The caller flushes before any
// dependent resources are destroyed. Bounded scratch; no allocation.
template<class Pool,class Set,std::size_t Slots=4,std::size_t Capacity=32>
class PoolBatch {
    static_assert(Slots>0 && Capacity>0 && Capacity<=UINT32_MAX);
    struct Bucket {
        Pool pool{};
        std::array<Set,Capacity> sets{};
        std::uint32_t count=0;
    };
    std::array<Bucket,Slots> buckets{};
    std::size_t victim=0;
    template<class Free> static void drain(Bucket& b,Free& free) {
        if(b.count){
            free(b.pool,b.count,b.sets.data());
            b.count=0;
        }
    }
public:
    template<class Free> void add(Pool pool,const Set& set,Free&& free) {
        Bucket* selected=nullptr;
        Bucket* empty=nullptr;
        for(auto& b:buckets){
            if(b.count && b.pool==pool){selected=&b;break;}
            if(!b.count && !empty)empty=&b;
        }
        if(!selected){
            selected=empty;
            if(!selected){
                selected=&buckets[victim];
                victim=(victim+1)%Slots;
                drain(*selected,free);
            }
            selected->pool=pool;
        }
        selected->sets[selected->count++]=set;
        if(selected->count==Capacity)drain(*selected,free);
    }
    template<class Free> void flush(Free&& free) {
        for(auto& b:buckets)drain(b,free);
    }
};
}
