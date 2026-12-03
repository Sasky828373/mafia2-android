#pragma once
#include <cstddef>
#include <cstdint>
#include <algorithm>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
namespace m2v42 {
inline std::uint32_t adler32(std::uint32_t checksum, const std::uint8_t* src, std::size_t n) {
    constexpr std::uint32_t base=65521;
    if (!src) return 1;
    std::uint32_t a=checksum&65535u,b=checksum>>16;
    // The guest uses zlib's NMAX bound: all intermediate sums fit uint32.
    // Normalize arbitrary initial values for the public helper.
    a%=base;b%=base;
#if defined(__aarch64__)
    const std::uint8_t weights[16]={16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1};
    const auto w=vld1q_u8(weights);
#endif
    while(n) {
        const auto block=std::min<std::size_t>(n,5552);
        n-=block;
        auto left=block;
#if defined(__aarch64__)
        // For each group of 16 bytes, add 16*a + sum((16-i)*byte[i])
        // to b and the unweighted sum to a. No overreads or approximation.
        while(left>=16) {
            const auto v=vld1q_u8(src);
            const auto lo=vmull_u8(vget_low_u8(v),vget_low_u8(w));
            const auto hi=vmull_high_u8(v,w);
            b+=16*a+vaddlvq_u16(lo)+vaddlvq_u16(hi);
            a+=vaddlvq_u8(v);
            src+=16;left-=16;
        }
#endif
        while(left--) { a+=*src++;b+=a; }
        a%=base;b%=base;
    }
    return (b<<16)|a;
}
}
