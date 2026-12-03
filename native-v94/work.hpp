#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2v94 {
struct SubmitPolicy { unsigned draws; bool queryFlush; };
inline constexpr SubmitPolicy policy(bool single,bool reference,bool demand,bool batch1024,bool batch512) {
    if(single)return {0,false};
    if(reference)return {256,true};
    return {demand?0u:batch1024?1024u:batch512?512u:256u,true};
}
constexpr std::size_t smallLimit=1024u*1024, largeLimit=16u*1024*1024;
inline constexpr bool scanSpare(bool cached,bool large,std::size_t bytes) {
    return cached && bytes<=(large?largeLimit:smallLimit);
}
template<class Scan,class Emit>
inline void spareRange(const std::uint8_t* old,const std::uint8_t* incoming,std::size_t first,std::size_t end,Scan scan,Emit emit) {
    if(end<=first)return;
    if(end-first<=smallLimit) {
        if(std::memcmp(old+first,incoming+first,end-first))scan(old,incoming,first,end,emit);
        return;
    }
    constexpr std::size_t chunk=16u*1024;
    while(first<end){
        const auto n=end-first<chunk?end-first:chunk;
        if(std::memcmp(old+first,incoming+first,n))scan(old,incoming,first,first+n,emit);
        first+=n;
    }
}
}
