#pragma once
#include <cstddef>
#include <cstring>
namespace m2vk::work {
// Return the first unequal unit, or end. All comparisons are in bounds.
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
// Return the exclusive right edge of the last unequal unit, or begin.
inline std::size_t lastChangedUnit(const unsigned char* a,const unsigned char* b,
                                  std::size_t begin,std::size_t end,std::size_t bytes) {
    if(begin==end)return begin;
    if(std::memcmp(a+(end-1)*bytes,b+(end-1)*bytes,bytes))return end;
    if(!std::memcmp(a+begin*bytes,b+begin*bytes,(end-begin-1)*bytes))return begin;
    std::size_t lo=begin,hi=end-1;
    while(hi-lo>1){
        const auto mid=lo+(hi-lo)/2;
        if(std::memcmp(a+mid*bytes,b+mid*bytes,(hi-mid)*bytes))lo=mid;
        else hi=mid;
    }
    return hi;
}
}
