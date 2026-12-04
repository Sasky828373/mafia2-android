#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace m2v138 {
// Only successful lookups are remembered. The registry must append
// immutable pointer identities and must never reclaim/reuse their slots.
template<class T,std::size_t N=16>
class StableFiberCache {
    static_assert(N && (N&(N-1))==0,"power of two cache size");
    struct Entry { std::uint32_t index=0; T* value=nullptr; };
    std::array<Entry,N> entries_{};
public:
    template<class Slow>
    T* get(std::uint32_t index,Slow slow) {
        auto& e=entries_[index&(N-1)];
        if(e.value && e.index==index) return e.value;
        T* value=slow(index);
        if(value) e={index,value};
        return value;
    }
};
}
