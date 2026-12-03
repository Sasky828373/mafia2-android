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
    a%=base;b%=base;
#if defined(__aarch64__)
    const std::uint8_t weights[16]={16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1};
    const auto w=vld1q_u8(weights);
#endif
    while(n) {
        const auto block=std::min<std::size_t>(n,5552);
        n-=block;
        auto left=block;
        const std::uint32_t groups=static_cast<std::uint32_t>(left/16);
        std::uint32_t sum=0,prefix=0,weighted=0;
#if defined(__aarch64__)
        // Accumulate across the complete bounded chunk, not a horizontal
        // reduction per vector. Each lane stays in range at NMAX=5552.
        uint32x4_t sums=vdupq_n_u32(0), prefixes=sums, weightsums=sums;
        for(std::uint32_t i=0;i<groups;++i) {
            const auto v=vld1q_u8(src);
            prefixes=vaddq_u32(prefixes,sums);
            sums=vpadalq_u16(sums,vpaddlq_u8(v));
            weightsums=vpadalq_u16(weightsums,vmull_u8(vget_low_u8(v),vget_low_u8(w)));
            weightsums=vpadalq_u16(weightsums,vmull_high_u8(v,w));
            src+=16;
        }
        sum=vaddvq_u32(sums);prefix=vaddvq_u32(prefixes);weighted=vaddvq_u32(weightsums);
#else
        // Same recurrence as the SIMD path for portable differential tests.
        for(std::uint32_t i=0;i<groups;++i) {
            prefix+=sum;
            for(unsigned j=0;j<16;++j) {sum+=src[j];weighted+=(16-j)*src[j];}
            src+=16;
        }
#endif
        b+=16*groups*a+16*prefix+weighted;
        a+=sum;
        left-=16*groups;
        while(left--) {a+=*src++;b+=a;}
        a%=base;b%=base;
    }
    return (b<<16)|a;
}
}
