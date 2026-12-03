#pragma once
#include <cstdint>
#include <cstring>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
namespace m2vk::work {
inline unsigned dirtyRegistersV80(const std::uint8_t* a,const std::uint8_t* b) {
#if defined(__aarch64__)
    const auto same=[](const std::uint8_t* x,const std::uint8_t* y) {
        return vceqq_u64(vreinterpretq_u64_u8(vld1q_u8(x)),vreinterpretq_u64_u8(vld1q_u8(y)));
    };
    const auto c0=same(a,b),c1=same(a+16,b+16),c2=same(a+32,b+32),c3=same(a+48,b+48);
    const auto p01=vandq_u64(vuzp1q_u64(c0,c1),vuzp2q_u64(c0,c1));
    const auto p23=vandq_u64(vuzp1q_u64(c2,c3),vuzp2q_u64(c2,c3));
    if(vgetq_lane_u64(vandq_u64(p01,p23),0)==UINT64_MAX &&
       vgetq_lane_u64(vandq_u64(p01,p23),1)==UINT64_MAX)return 0;
    return unsigned(vgetq_lane_u64(p01,0)==0) |
          (unsigned(vgetq_lane_u64(p01,1)==0)<<1) |
          (unsigned(vgetq_lane_u64(p23,0)==0)<<2) |
          (unsigned(vgetq_lane_u64(p23,1)==0)<<3);
#else
    if (!std::memcmp(a,b,64)) return 0;
    unsigned mask=0;
    for(unsigned i=0;i<4;++i)if(std::memcmp(a+16*i,b+16*i,16))mask|=1u<<i;
    return mask;
#endif
}
}
