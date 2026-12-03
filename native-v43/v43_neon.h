#pragma once
#include <stdint.h>
#include <string.h>
#include "runtime_simd.h"

#if defined(__aarch64__)
#include <arm_neon.h>
/* The guest runtime passes a separate source snapshot. Loads use memcpy
 * to avoid alignment and strict-aliasing assumptions on guest registers.
 * Both operands are read before any stores. Only the exact 8/16 bytes
 * are touched. No host FP contraction or guest memory-order changes. */
static inline void V43_VPaddB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vaddq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vadd_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddB(d,s,n);
}
static inline void V43_VPaddW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vaddq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vadd_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddW(d,s,n);
}
static inline void V43_VPaddD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vaddq_u32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint32x2_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vadd_u32(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddD(d,s,n);
}
static inline void V43_VPaddQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint64x2_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint64x2_t r=vaddq_u64(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint64x1_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint64x1_t r=vadd_u64(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddQ(d,s,n);
}
static inline void V43_VPsubB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vsubq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vsub_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubB(d,s,n);
}
static inline void V43_VPsubW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vsubq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vsub_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubW(d,s,n);
}
static inline void V43_VPsubD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vsubq_u32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint32x2_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vsub_u32(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubD(d,s,n);
}
static inline void V43_VPsubQ(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint64x2_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint64x2_t r=vsubq_u64(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint64x1_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint64x1_t r=vsub_u64(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubQ(d,s,n);
}
static inline void V43_VPaddSB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int8x16_t r=vqaddq_s8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int8x8_t r=vqadd_s8(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddSB(d,s,n);
}
static inline void V43_VPaddSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vqaddq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vqadd_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddSW(d,s,n);
}
static inline void V43_VPaddUSB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vqaddq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vqadd_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddUSB(d,s,n);
}
static inline void V43_VPaddUSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vqaddq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vqadd_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPaddUSW(d,s,n);
}
static inline void V43_VPsubSB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int8x16_t r=vqsubq_s8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int8x8_t r=vqsub_s8(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubSB(d,s,n);
}
static inline void V43_VPsubSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vqsubq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vqsub_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubSW(d,s,n);
}
static inline void V43_VPsubUSB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vqsubq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vqsub_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubUSB(d,s,n);
}
static inline void V43_VPsubUSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vqsubq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vqsub_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPsubUSW(d,s,n);
}
static inline void V43_VPmullW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vmulq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vmul_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPmullW(d,s,n);
}
static inline void V43_VPcmpeqB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vceqq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vceq_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpeqB(d,s,n);
}
static inline void V43_VPcmpeqW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vceqq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vceq_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpeqW(d,s,n);
}
static inline void V43_VPcmpeqD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint32x4_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vceqq_u32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint32x2_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vceq_u32(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpeqD(d,s,n);
}
static inline void V43_VPcmpgtB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vcgtq_s8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vcgt_s8(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpgtB(d,s,n);
}
static inline void V43_VPcmpgtW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vcgtq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vcgt_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpgtW(d,s,n);
}
static inline void V43_VPcmpgtD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int32x4_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint32x4_t r=vcgtq_s32(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int32x2_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint32x2_t r=vcgt_s32(a,b);
        memcpy(d,&r,8);return;
    }
    VPcmpgtD(d,s,n);
}
static inline void V43_VPminUB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vminq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vmin_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPminUB(d,s,n);
}
static inline void V43_VPmaxUB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vmaxq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vmax_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPmaxUB(d,s,n);
}
static inline void V43_VPminSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vminq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vmin_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPminSW(d,s,n);
}
static inline void V43_VPmaxSW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        int16x8_t r=vmaxq_s16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vmax_s16(a,b);
        memcpy(d,&r,8);return;
    }
    VPmaxSW(d,s,n);
}
static inline void V43_VPavgB(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vrhaddq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vrhadd_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPavgB(d,s,n);
}
static inline void V43_VPavgW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x8_t r=vrhaddq_u16(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vrhadd_u16(a,b);
        memcpy(d,&r,8);return;
    }
    VPavgW(d,s,n);
}
static inline void V43_VPand(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vandq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vand_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPand(d,s,n);
}
static inline void V43_VPandn(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vbicq_u8(b,a);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vbic_u8(b,a);
        memcpy(d,&r,8);return;
    }
    VPandn(d,s,n);
}
static inline void V43_VPor(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=vorrq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=vorr_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPor(d,s,n);
}
static inline void V43_VPxor(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;
        memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t r=veorq_u8(a,b);
        memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;
        memcpy(&a,d,8);memcpy(&b,s,8);
        uint8x8_t r=veor_u8(a,b);
        memcpy(d,&r,8);return;
    }
    VPxor(d,s,n);
}

static inline void V43_VPmulhW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        int16x4_t lo=vshrn_n_s32(vmull_s16(vget_low_s16(a),vget_low_s16(b)),16);
        int16x4_t hi=vshrn_n_s32(vmull_high_s16(a,b),16);
        int16x8_t r=vcombine_s16(lo,hi);memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        int16x4_t r=vshrn_n_s32(vmull_s16(a,b),16);memcpy(d,&r,8);return;
    }
    VPmulhW(d,s,n);
}
static inline void V43_VPmulhUW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint16x4_t lo=vshrn_n_u32(vmull_u16(vget_low_u16(a),vget_low_u16(b)),16);
        uint16x4_t hi=vshrn_n_u32(vmull_high_u16(a,b),16);
        uint16x8_t r=vcombine_u16(lo,hi);memcpy(d,&r,16);return;
    }
    if(n==8) {
        uint16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint16x4_t r=vshrn_n_u32(vmull_u16(a,b),16);memcpy(d,&r,8);return;
    }
    VPmulhUW(d,s,n);
}
static inline void V43_VPmaddWD(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        int16x8_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        int32x4_t lo=vmull_s16(vget_low_s16(a),vget_low_s16(b));
        int32x4_t hi=vmull_high_s16(a,b);
        int32x4_t r=vpaddq_s32(lo,hi);memcpy(d,&r,16);return;
    }
    if(n==8) {
        int16x4_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        int32x4_t p=vmull_s16(a,b);
        int32x2_t r=vpadd_s32(vget_low_s32(p),vget_high_s32(p));
        /* vpadd on low/high halves yields p0+p1 and p2+p3. */
        memcpy(d,&r,8);return;
    }
    VPmaddWD(d,s,n);
}
static inline void V43_VPsadBW(uint8_t* d,const uint8_t* s,int n) {
    if(n==16) {
        uint8x16_t a,b;memcpy(&a,d,16);memcpy(&b,s,16);
        uint8x16_t x=vabdq_u8(a,b);
        uint64_t r[2]={vaddlv_u8(vget_low_u8(x)),vaddlv_u8(vget_high_u8(x))};
        memcpy(d,r,16);return;
    }
    if(n==8) {
        uint8x8_t a,b;memcpy(&a,d,8);memcpy(&b,s,8);
        uint64_t r=vaddlv_u8(vabd_u8(a,b));memcpy(d,&r,8);return;
    }
    VPsadBW(d,s,n);
}
#else
#define V43_VPaddB VPaddB
#define V43_VPaddW VPaddW
#define V43_VPaddD VPaddD
#define V43_VPaddQ VPaddQ
#define V43_VPsubB VPsubB
#define V43_VPsubW VPsubW
#define V43_VPsubD VPsubD
#define V43_VPsubQ VPsubQ
#define V43_VPaddSB VPaddSB
#define V43_VPaddSW VPaddSW
#define V43_VPaddUSB VPaddUSB
#define V43_VPaddUSW VPaddUSW
#define V43_VPsubSB VPsubSB
#define V43_VPsubSW VPsubSW
#define V43_VPsubUSB VPsubUSB
#define V43_VPsubUSW VPsubUSW
#define V43_VPmullW VPmullW
#define V43_VPcmpeqB VPcmpeqB
#define V43_VPcmpeqW VPcmpeqW
#define V43_VPcmpeqD VPcmpeqD
#define V43_VPcmpgtB VPcmpgtB
#define V43_VPcmpgtW VPcmpgtW
#define V43_VPcmpgtD VPcmpgtD
#define V43_VPminUB VPminUB
#define V43_VPmaxUB VPmaxUB
#define V43_VPminSW VPminSW
#define V43_VPmaxSW VPmaxSW
#define V43_VPavgB VPavgB
#define V43_VPavgW VPavgW
#define V43_VPand VPand
#define V43_VPandn VPandn
#define V43_VPor VPor
#define V43_VPxor VPxor
#define V43_VPmulhW VPmulhW
#define V43_VPmulhUW VPmulhUW
#define V43_VPmaddWD VPmaddWD
#define V43_VPsadBW VPsadBW
#endif
#ifdef M2V43_REMAP
#define VPaddB V43_VPaddB
#define VPaddW V43_VPaddW
#define VPaddD V43_VPaddD
#define VPaddQ V43_VPaddQ
#define VPsubB V43_VPsubB
#define VPsubW V43_VPsubW
#define VPsubD V43_VPsubD
#define VPsubQ V43_VPsubQ
#define VPaddSB V43_VPaddSB
#define VPaddSW V43_VPaddSW
#define VPaddUSB V43_VPaddUSB
#define VPaddUSW V43_VPaddUSW
#define VPsubSB V43_VPsubSB
#define VPsubSW V43_VPsubSW
#define VPsubUSB V43_VPsubUSB
#define VPsubUSW V43_VPsubUSW
#define VPmullW V43_VPmullW
#define VPcmpeqB V43_VPcmpeqB
#define VPcmpeqW V43_VPcmpeqW
#define VPcmpeqD V43_VPcmpeqD
#define VPcmpgtB V43_VPcmpgtB
#define VPcmpgtW V43_VPcmpgtW
#define VPcmpgtD V43_VPcmpgtD
#define VPminUB V43_VPminUB
#define VPmaxUB V43_VPmaxUB
#define VPminSW V43_VPminSW
#define VPmaxSW V43_VPmaxSW
#define VPavgB V43_VPavgB
#define VPavgW V43_VPavgW
#define VPand V43_VPand
#define VPandn V43_VPandn
#define VPor V43_VPor
#define VPxor V43_VPxor
#define VPmulhW V43_VPmulhW
#define VPmulhUW V43_VPmulhUW
#define VPmaddWD V43_VPmaddWD
#define VPsadBW V43_VPsadBW
#endif
