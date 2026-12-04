#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace m2v114 {
// Keep the original free order. Never mix handles from different pools.
// The caller owns synchronization and selects only completed resources.
// Explicit flush before freeing dependent resources. No destructor callbacks.
template<class Pool,class Set,std::size_t Capacity=32>
class DescriptorBatch {
    static_assert(Capacity>0 && Capacity<=UINT32_MAX);
    Pool pool{};
    std::array<Set,Capacity> sets{};
    std::uint32_t count=0;
public:
    template<class Free> void flush(Free&& free) {
        if(!count)return;
        free(pool,count,sets.data());
        count=0;
    }
    template<class Free> void add(Pool owner,Set set,Free&& free) {
        if(count && (owner!=pool || count==Capacity))flush(free);
        pool=owner;
        sets[count++]=set;
    }
};
}
