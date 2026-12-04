#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
namespace m2v141 {
// Each 32-bit guest bool is normalized to a 16-byte vector {0|1,0,0,0}.
// Byte loads/stores allow unaligned banks and packed storage without aliasing.
template<bool Compare>
inline bool normalize(const std::uint8_t* src,std::size_t n,
                      std::uint8_t* dst,const std::uint8_t* old) {
#if defined(__aarch64__)
    const uint32x4_t zero=vdupq_n_u32(0);
    for(;n>=4;n-=4,src+=16){
        const auto v=vreinterpretq_u32_u8(vld1q_u8(src));
        const auto bits=vshrq_n_u32(vmvnq_u32(vceqq_u32(v,zero)),31);
        const auto lo=vreinterpretq_u64_u32(vzip1q_u32(bits,zero));
        const auto hi=vreinterpretq_u64_u32(vzip2q_u32(bits,zero));
        const auto z=vreinterpretq_u64_u32(zero);
        const auto a=vreinterpretq_u8_u64(vzip1q_u64(lo,z));
        const auto b=vreinterpretq_u8_u64(vzip2q_u64(lo,z));
        const auto c=vreinterpretq_u8_u64(vzip1q_u64(hi,z));
        const auto d=vreinterpretq_u8_u64(vzip2q_u64(hi,z));
        if constexpr(Compare){
            auto diff=vorrq_u8(veorq_u8(vld1q_u8(old),a),veorq_u8(vld1q_u8(old+16),b));
            diff=vorrq_u8(diff,vorrq_u8(veorq_u8(vld1q_u8(old+32),c),veorq_u8(vld1q_u8(old+48),d)));
            if(vmaxvq_u8(diff))return false;
            old+=64;
        }else{
            vst1q_u8(dst,a);vst1q_u8(dst+16,b);
            vst1q_u8(dst+32,c);vst1q_u8(dst+48,d);
            dst+=64;
        }
    }
#endif
    for(std::size_t i=0;i<n;++i){
        std::uint32_t value;
        std::memcpy(&value,src+i*4,4);
        const std::uint32_t expected[4]={value!=0?1u:0u,0,0,0};
        if constexpr(Compare){if(std::memcmp(old+i*16,expected,16))return false;}
        else std::memcpy(dst+i*16,expected,16);
    }
    return true;
}
}
