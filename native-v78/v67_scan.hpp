#pragma once
#include <cstddef>
#include <cstring>
namespace m2vk::work {
inline std::size_t firstChangedUnit(const unsigned char* a,const unsigned char* b,
                                    std::size_t end,std::size_t bytes) {
    if(!end)return end;
    if(std::memcmp(a,b,bytes))return 0;
    if(!std::memcmp(a+bytes,b+bytes,(end-1)*bytes))return end;
    std::size_t lo=1,hi=end;
    while(hi-lo>1){
        const auto mid=lo+(hi-lo)/2;
        if(std::memcmp(a+lo*bytes,b+lo*bytes,(mid-lo)*bytes))hi=mid;
        else lo=mid;
    }
    return lo;
}
inline std::size_t lastChangedUnit(const unsigned char* a,const unsigned char* b,
                                  std::size_t begin,std::size_t end,std::size_t bytes) {
    if(begin==end)return begin;
    if(std::memcmp(a+(end-1)*bytes,b+(end-1)*bytes,bytes))return end;
    // Search a small suffix first, then grow disjoint comparison blocks.
    // The failed block alone is refined; a verified suffix is never reread.
    std::size_t edge=end-1, span=1;
    while(edge>begin) {
        const auto remaining=edge-begin;
        const auto count=span<remaining?span:remaining;
        const auto start=edge-count;
        if(std::memcmp(a+start*bytes,b+start*bytes,count*bytes)) {
            auto lo=start,hi=edge;
            while(hi-lo>1) {
                const auto mid=lo+(hi-lo)/2;
                if(std::memcmp(a+mid*bytes,b+mid*bytes,(hi-mid)*bytes))lo=mid;
                else hi=mid;
            }
            return hi;
        }
        edge=start;
        // Clamp before doubling to avoid unsigned overflow.
        const auto rest=edge-begin;
        span=span>rest/2?rest:span*2;
    }
    return begin;
}
}
