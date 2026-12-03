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
    auto hi=end-1;
    // Probe at most 64 bytes near the end, then use one bulk comparison.
    if(bytes && bytes<=32 && hi-begin>=2) {
        const auto count=64/bytes<hi-begin?64/bytes:hi-begin;
        const auto start=hi-count;
        if(std::memcmp(a+start*bytes,b+start*bytes,count*bytes)) {
            auto lo=start;
            while(hi-lo>1) {
                const auto mid=lo+(hi-lo)/2;
                if(std::memcmp(a+mid*bytes,b+mid*bytes,(hi-mid)*bytes))lo=mid;
                else hi=mid;
            }
            return hi;
        }
        hi=start;
    }
    if(hi==begin || !std::memcmp(a+begin*bytes,b+begin*bytes,(hi-begin)*bytes))return begin;
    auto lo=begin;
    while(hi-lo>1){
        const auto mid=lo+(hi-lo)/2;
        if(std::memcmp(a+mid*bytes,b+mid*bytes,(hi-mid)*bytes))lo=mid;
        else hi=mid;
    }
    return hi;
}
}
