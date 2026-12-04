#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2v107 {
// In-memory only. Full byte equality remains the identity check.
template<class Word>
inline std::uint64_t shaderHash(const Word* p,std::size_t n) {
    constexpr std::uint64_t m=0x9e3779b185ebca87ull;
    std::uint64_t a=0x243f6a8885a308d3ull,b=0x13198a2e03707344ull;
    std::uint64_t c=0xa4093822299f31d0ull,d=0x082efa98ec4e6c89ull;
    std::size_t i=0;
    for(;n-i>=4;i+=4){a=(a^p[i])*m;b=(b^p[i+1])*m;c=(c^p[i+2])*m;d=(d^p[i+3])*m;}
    auto h=a^((b<<13)|(b>>51))^((c<<29)|(c>>35))^((d<<47)|(d>>17))^(n*m);
    for(;i<n;++i)h=(h^p[i])*m;
    h^=h>>30;h*=0xbf58476d1ce4e5b9ull;h^=h>>27;h*=0x94d049bb133111ebull;
    return h^(h>>31);
}
// Caller owns a completed slot; shadow is ordinary RAM or host-cached dst.
// src is a separate packed temporary. Compare complete 16-byte registers.
inline std::size_t uploadSmall(std::uint8_t* dst,std::uint8_t* shadow,const std::uint8_t* src,std::size_t n) {
    if(!n||!std::memcmp(shadow,src,n))return 0;
    // Compare each register once after the fast all-equal test.
    // Close a dirty run at the first clean register; never compare it again.
    std::size_t written=0, first=n;
    const auto flush=[&](std::size_t end){
        if(first==n)return;
        std::memcpy(dst+first,src+first,end-first);
        if(dst!=shadow)std::memcpy(shadow+first,src+first,end-first);
        written+=end-first;
        first=n;
    };
    for(std::size_t i=0;i<n;i+=16){
        const auto len=std::min(n-i,std::size_t(16));
        if(std::memcmp(shadow+i,src+i,len)){
            if(first==n)first=i;
        }else flush(i);
    }
    flush(n);
    return written;
}
}
