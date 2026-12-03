#pragma once
#include <cstdint>
#include <cstring>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
namespace m2v62 {
// Called only for validated DEFLATE matches. Each repeated 32-byte
// pattern is a multiple of the original distance, so phase is exact.
inline bool repeat32(std::uint8_t* out,unsigned distance,unsigned length) {
    if(length<64 || !(distance==2||distance==4||distance==8||distance==16||distance==32))return false;
#if defined(__aarch64__)
    uint8x16_t a,b;
    switch(distance) {
    case 2: {std::uint16_t v;std::memcpy(&v,out-2,2);a=vreinterpretq_u8_u16(vdupq_n_u16(v));b=a;break;}
    case 4: {std::uint32_t v;std::memcpy(&v,out-4,4);a=vreinterpretq_u8_u32(vdupq_n_u32(v));b=a;break;}
    case 8: {std::uint64_t v;std::memcpy(&v,out-8,8);a=vreinterpretq_u8_u64(vdupq_n_u64(v));b=a;break;}
    case 16:a=vld1q_u8(out-16);b=a;break;
    default:a=vld1q_u8(out-32);b=vld1q_u8(out-16);break;
    }
    while(length>=32) {vst1q_u8(out,a);vst1q_u8(out+16,b);out+=32;length-=32;}
    if(length>=16){vst1q_u8(out,a);out+=16;length-=16;a=b;}
    if(length){alignas(16) std::uint8_t tail[16];vst1q_u8(tail,a);std::memcpy(out,tail,length);}
#else
    alignas(16) std::uint8_t pattern[32];
    std::memcpy(pattern,out-distance,distance);
    for(unsigned n=distance;n<32;n*=2)std::memcpy(pattern+n,pattern,n);
    while(length>=32){std::memcpy(out,pattern,32);out+=32;length-=32;}
    if(length)std::memcpy(out,pattern,length);
#endif
    return true;
}
}
