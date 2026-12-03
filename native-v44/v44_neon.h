#pragma once
#include <stdint.h>
#include <string.h>
#include "runtime_simd.h"

/* AArch64 packed integer semantics. Loads/stores are exact width.
 * Guest vector source operands are already snapshotted. */
#if defined(__aarch64__)
#include <arm_neon.h>
static inline void V44_VPmulUDQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint64x2_t r=vmull_u32(vget_low_u32(vuzp1q_u32(a,a)),
                               vget_low_u32(vuzp1q_u32(b,b)));
        memcpy(d,&r,16);return;
    }
    VPmulUDQ(d,s,n);
}
static inline void V44_VPacksSWB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        int8x16_t r=vcombine_s8(vqmovn_s16(a),vqmovn_s16(b));
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        int8x8_t r=vqmovn_s16(vcombine_s16(a,b));
        memcpy(d,&r,8);return;
    }
    VPacksSWB(d,s,n);
}
static inline void V44_VPacksSDW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int32x4_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vcombine_s16(vqmovn_s32(a),vqmovn_s32(b));
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int32x2_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vqmovn_s32(vcombine_s32(a,b));
        memcpy(d,&r,8);return;
    }
    VPacksSDW(d,s,n);
}
static inline void V44_VPackUSWB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vcombine_u8(vqmovun_s16(a),vqmovun_s16(b));
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vqmovun_s16(vcombine_s16(a,b));
        memcpy(d,&r,8);return;
    }
    VPackUSWB(d,s,n);
}
static inline void V44_VPunpcklBW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vzip1q_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vzip1_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpcklBW(d,s,n);
}
static inline void V44_VPunpckhBW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vzip2q_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vzip2_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpckhBW(d,s,n);
}
static inline void V44_VPunpcklWD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vzip1q_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vzip1_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpcklWD(d,s,n);
}
static inline void V44_VPunpckhWD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vzip2q_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vzip2_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpckhWD(d,s,n);
}
static inline void V44_VPunpcklDQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vzip1q_u32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint32x2_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vzip1_u32(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpcklDQ(d,s,n);
}
static inline void V44_VPunpckhDQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vzip2q_u32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint32x2_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vzip2_u32(a,b);
        memcpy(d,&r,8);return;
    }
    VPunpckhDQ(d,s,n);
}
static inline void V44_VPunpcklQDQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint64x2_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint64x2_t r=vzip1q_u64(a,b);
        memcpy(d,&r,16);return;
    }
    VPunpcklQDQ(d,s,n);
}
static inline void V44_VPunpckhQDQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint64x2_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint64x2_t r=vzip2q_u64(a,b);
        memcpy(d,&r,16);return;
    }
    VPunpckhQDQ(d,s,n);
}
static inline void V44_VPsllW(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsllW(d,count,n);return; }
    if(!count)return;
    if(count>=16) { memset(d,0,(size_t)n);return; }
    const int16_t amount=(int16_t)((int64_t)count);
    if(n==16) {
        uint16x8_t a;memcpy(&a,d,16);
        uint16x8_t r=vshlq_u16(a,vdupq_n_s16(amount));
        memcpy(d,&r,16);
    } else {
        uint16x4_t a;memcpy(&a,d,8);
        uint16x4_t r=vshl_u16(a,vdup_n_s16(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsllD(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsllD(d,count,n);return; }
    if(!count)return;
    if(count>=32) { memset(d,0,(size_t)n);return; }
    const int32_t amount=(int32_t)((int64_t)count);
    if(n==16) {
        uint32x4_t a;memcpy(&a,d,16);
        uint32x4_t r=vshlq_u32(a,vdupq_n_s32(amount));
        memcpy(d,&r,16);
    } else {
        uint32x2_t a;memcpy(&a,d,8);
        uint32x2_t r=vshl_u32(a,vdup_n_s32(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsllQ(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsllQ(d,count,n);return; }
    if(!count)return;
    if(count>=64) { memset(d,0,(size_t)n);return; }
    const int64_t amount=(int64_t)((int64_t)count);
    if(n==16) {
        uint64x2_t a;memcpy(&a,d,16);
        uint64x2_t r=vshlq_u64(a,vdupq_n_s64(amount));
        memcpy(d,&r,16);
    } else {
        uint64x1_t a;memcpy(&a,d,8);
        uint64x1_t r=vshl_u64(a,vdup_n_s64(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsrlW(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsrlW(d,count,n);return; }
    if(!count)return;
    if(count>=16) { memset(d,0,(size_t)n);return; }
    const int16_t amount=(int16_t)(-(int64_t)count);
    if(n==16) {
        uint16x8_t a;memcpy(&a,d,16);
        uint16x8_t r=vshlq_u16(a,vdupq_n_s16(amount));
        memcpy(d,&r,16);
    } else {
        uint16x4_t a;memcpy(&a,d,8);
        uint16x4_t r=vshl_u16(a,vdup_n_s16(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsrlD(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsrlD(d,count,n);return; }
    if(!count)return;
    if(count>=32) { memset(d,0,(size_t)n);return; }
    const int32_t amount=(int32_t)(-(int64_t)count);
    if(n==16) {
        uint32x4_t a;memcpy(&a,d,16);
        uint32x4_t r=vshlq_u32(a,vdupq_n_s32(amount));
        memcpy(d,&r,16);
    } else {
        uint32x2_t a;memcpy(&a,d,8);
        uint32x2_t r=vshl_u32(a,vdup_n_s32(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsrlQ(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsrlQ(d,count,n);return; }
    if(!count)return;
    if(count>=64) { memset(d,0,(size_t)n);return; }
    const int64_t amount=(int64_t)(-(int64_t)count);
    if(n==16) {
        uint64x2_t a;memcpy(&a,d,16);
        uint64x2_t r=vshlq_u64(a,vdupq_n_s64(amount));
        memcpy(d,&r,16);
    } else {
        uint64x1_t a;memcpy(&a,d,8);
        uint64x1_t r=vshl_u64(a,vdup_n_s64(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsraW(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsraW(d,count,n);return; }
    if(!count)return;
    if(count>=16)count=15;
    const int16_t amount=(int16_t)(-(int64_t)count);
    if(n==16) {
        int16x8_t a;memcpy(&a,d,16);
        int16x8_t r=vshlq_s16(a,vdupq_n_s16(amount));
        memcpy(d,&r,16);
    } else {
        int16x4_t a;memcpy(&a,d,8);
        int16x4_t r=vshl_s16(a,vdup_n_s16(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsraD(uint8_t* d,uint64_t count,int n) {
    if(n!=8 && n!=16) { VPsraD(d,count,n);return; }
    if(!count)return;
    if(count>=32)count=31;
    const int32_t amount=(int32_t)(-(int64_t)count);
    if(n==16) {
        int32x4_t a;memcpy(&a,d,16);
        int32x4_t r=vshlq_s32(a,vdupq_n_s32(amount));
        memcpy(d,&r,16);
    } else {
        int32x2_t a;memcpy(&a,d,8);
        int32x2_t r=vshl_s32(a,vdup_n_s32(amount));
        memcpy(d,&r,8);
    }
}
static inline void V44_VPsrlDQ(uint8_t* d,uint64_t count,int n) {
    if(n!=16) { VPsrlDQ(d,count,n);return; }
    if(!count)return;
    if(count>=16) { memset(d,0,16);return; }
    static const uint8_t lanes[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
    const uint8x16_t a=vld1q_u8(d);
    const uint8x16_t indices=vaddq_u8(vld1q_u8(lanes),vdupq_n_u8((uint8_t)count));
    vst1q_u8(d,vqtbl1q_u8(a,indices));
}
static inline void V44_VPsllDQ(uint8_t* d,uint64_t count,int n) {
    if(n!=16) { VPsllDQ(d,count,n);return; }
    if(!count)return;
    if(count>=16) { memset(d,0,16);return; }
    static const uint8_t lanes[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
    const uint8x16_t a=vld1q_u8(d);
    const uint8x16_t indices=vsubq_u8(vld1q_u8(lanes),vdupq_n_u8((uint8_t)count));
    vst1q_u8(d,vqtbl1q_u8(a,indices));
}

static inline uint32_t V44_VPmovmskB(const uint8_t* s,int n) {
    static const uint8_t weights[8]={1,2,4,8,16,32,64,128};
    if(n==8||n==16) {
        const uint8x8_t w=vld1_u8(weights);
        uint8x8_t a=vld1_u8(s);
        /* Shift the sign bits to all-one lane masks before weighting. */
        uint32_t m=vaddv_u8(vand_u8(vreinterpret_u8_s8(vshr_n_s8(vreinterpret_s8_u8(a),7)),w));
        if(n==16) {
            a=vld1_u8(s+8);
            m|=(uint32_t)vaddv_u8(vand_u8(vreinterpret_u8_s8(vshr_n_s8(vreinterpret_s8_u8(a),7)),w))<<8;
        }
        return m;
    }
    return VPmovmskB(s,n);
}
static inline void V44_VPshufW(uint8_t* d,const uint8_t* s,uint8_t imm) {
    uint8_t indices[8];
    for(unsigned i=0;i<4;++i) {
        indices[2*i]=(uint8_t)(2*((imm>>(2*i))&3));
        indices[2*i+1]=(uint8_t)(indices[2*i]+1);
    }
    const uint8x8_t a=vld1_u8(s);
    vst1_u8(d,vqtbl1_u8(vcombine_u8(a,vdup_n_u8(0)),vld1_u8(indices)));
}
#else
#define V44_VPmulUDQ VPmulUDQ
#define V44_VPacksSWB VPacksSWB
#define V44_VPacksSDW VPacksSDW
#define V44_VPackUSWB VPackUSWB
#define V44_VPunpcklBW VPunpcklBW
#define V44_VPunpckhBW VPunpckhBW
#define V44_VPunpcklWD VPunpcklWD
#define V44_VPunpckhWD VPunpckhWD
#define V44_VPunpcklDQ VPunpcklDQ
#define V44_VPunpckhDQ VPunpckhDQ
#define V44_VPunpcklQDQ VPunpcklQDQ
#define V44_VPunpckhQDQ VPunpckhQDQ
#define V44_VPsllW VPsllW
#define V44_VPsllD VPsllD
#define V44_VPsllQ VPsllQ
#define V44_VPsrlW VPsrlW
#define V44_VPsrlD VPsrlD
#define V44_VPsrlQ VPsrlQ
#define V44_VPsraW VPsraW
#define V44_VPsraD VPsraD
#define V44_VPsrlDQ VPsrlDQ
#define V44_VPsllDQ VPsllDQ
#define V44_VPmovmskB VPmovmskB
#define V44_VPshufW VPshufW
#endif
#if defined(M2V44_REMAP) && defined(__aarch64__)
#define VPmulUDQ V44_VPmulUDQ
#define VPacksSWB V44_VPacksSWB
#define VPacksSDW V44_VPacksSDW
#define VPackUSWB V44_VPackUSWB
#define VPunpcklBW V44_VPunpcklBW
#define VPunpckhBW V44_VPunpckhBW
#define VPunpcklWD V44_VPunpcklWD
#define VPunpckhWD V44_VPunpckhWD
#define VPunpcklDQ V44_VPunpcklDQ
#define VPunpckhDQ V44_VPunpckhDQ
#define VPunpcklQDQ V44_VPunpcklQDQ
#define VPunpckhQDQ V44_VPunpckhQDQ
#define VPsllW V44_VPsllW
#define VPsllD V44_VPsllD
#define VPsllQ V44_VPsllQ
#define VPsrlW V44_VPsrlW
#define VPsrlD V44_VPsrlD
#define VPsrlQ V44_VPsrlQ
#define VPsraW V44_VPsraW
#define VPsraD V44_VPsraD
#define VPsrlDQ V44_VPsrlDQ
#define VPsllDQ V44_VPsllDQ
#define VPmovmskB V44_VPmovmskB
#define VPshufW V44_VPshufW
#endif
