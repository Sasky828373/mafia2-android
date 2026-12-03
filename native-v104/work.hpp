#pragma once
#include <atomic>
#include <cstdint>
namespace m2v104 {
constexpr std::uint32_t invalidOffset=UINT32_MAX;
inline constexpr std::uint32_t importOffset(std::uint32_t base,std::uint32_t target,std::uint32_t size) {
    const auto offset=target-base;
    return base && offset<size ? offset : invalidOffset;
}
template<class Now> inline bool traceActive(std::atomic<std::uint64_t>& deadline,Now now) {
    auto observed=deadline.load(std::memory_order_relaxed);
    while(observed) {
        if(observed>now())return true;
        // Never clear a new recording armed after our initial read.
        if(deadline.compare_exchange_strong(observed,0,std::memory_order_relaxed))return false;
    }
    return false;
}
}
