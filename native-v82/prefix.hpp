#pragma once
#include <cstddef>
#include <cstring>
namespace m2vk::work {
inline std::size_t firstChangedUnitV82(const unsigned char* a,const unsigned char* b,
                                      std::size_t end,std::size_t bytes) {
    if(!end || !bytes)return end;
    if(std::memcmp(a,b,bytes))return 0;
    if(end==1)return end;
    std::size_t lo=1,hi=end;
    // A bounded probe avoids bisecting a long row when the change is near its edge.
    if(bytes<=32 && end>1+64/bytes) {
        const auto limit=1+64/bytes;
        if(std::memcmp(a+bytes,b+bytes,(limit-1)*bytes))hi=limit;
        else lo=limit;
    }
    if(hi==end && !std::memcmp(a+lo*bytes,b+lo*bytes,(end-lo)*bytes))return end;
    while(hi-lo>1){
        const auto mid=lo+(hi-lo)/2;
        if(std::memcmp(a+lo*bytes,b+lo*bytes,(mid-lo)*bytes))hi=mid;
        else lo=mid;
    }
    return lo;
}
}
