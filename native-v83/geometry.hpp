#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2vk::work {
inline bool largeSparseCandidate(const std::uint8_t* a,const std::uint8_t* b,
                                std::size_t first,std::size_t end) {
    if(end<first)return false;
    const auto length=end-first;
    if(length<=1024*1024 || length>16*1024*1024)return false;
    unsigned equal=0;
    for(unsigned i=0;i<8;++i){
        const auto p=first+((length-64)*(2*i+1))/16;
        if(!std::memcmp(a+p,b+p,64) && ++equal==6)return true;
    }
    return false;
}
// Coarse exact memcmp is worthwhile for sparse ordinary ranges too.
inline constexpr bool coarseSparseScan(std::size_t length,bool largeSparse) {
    return largeSparse || (length>=64*1024 && length<=1024*1024);
}
template<class Scan,class Emit>
inline void hierarchicalGeometry(const std::uint8_t* a,const std::uint8_t* b,
                                 std::size_t first,std::size_t end,Scan scan,Emit emit) {
    constexpr std::size_t chunk=16*1024;
    for(auto p=first;p<end;){
        const auto n=end-p<chunk?end-p:chunk;
        if(std::memcmp(a+p,b+p,n))scan(a,b,p,p+n,emit);
        p+=n;
    }
}
}
