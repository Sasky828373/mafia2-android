#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2vk::work {
// first is the beginning of a register already proven different.
inline std::size_t uploadDenseRangeV92(std::uint8_t* gpu,std::uint8_t* shadow,
                                      const std::uint8_t* next,std::size_t bytes,
                                      std::size_t first) {
    if(first>=bytes)return 0;
    std::size_t end=bytes;
    // Reject complete equal 64-byte groups from the tail, then refine
    // to the original 16-byte register boundaries (including partial tail).
    while(end-first>16 && (end&15u)) {
        const auto start=end&~std::size_t(15);
        if(start<first || std::memcmp(shadow+start,next+start,end-start))break;
        end=start;
    }
    if(!(end&15u)) {
        while(end-first>64 && !std::memcmp(shadow+end-64,next+end-64,64))end-=64;
        while(end-first>16 && !std::memcmp(shadow+end-16,next+end-16,16))end-=16;
    }
    const auto n=end-first;
    std::memcpy(gpu+first,next+first,n);
    std::memcpy(shadow+first,next+first,n);
    return n;
}
}
