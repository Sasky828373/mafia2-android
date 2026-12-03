#pragma once
#include <stdint.h>
#include "m2_cull.h"
#if defined(__aarch64__)
#include <arm_neon.h>
#if defined(__clang__)
#pragma clang fp contract(off)
#endif
namespace m2v40 {
struct Box {
    float c[4], e[4];
    Box(const float* mn, const float* mx) {
        for (int i=0;i<3;++i) {
            c[i]=(mn[i]+mx[i])*0.5f+0.0f;
            e[i]=mx[i]-c[i];
        }
        c[3]=1.0f; e[3]=0.0f;
    }
    void four(const float* planes, uint32x4_t& inside, uint32x4_t& cross) const {
        const auto p=vld4q_f32(planes);
        const auto t0=vmulq_n_f32(vabsq_f32(p.val[0]),e[0]);
        const auto t1=vmulq_n_f32(vabsq_f32(p.val[1]),e[1]);
        const auto t2=vmulq_n_f32(vabsq_f32(p.val[2]),e[2]);
        const auto t3=vmulq_n_f32(vabsq_f32(p.val[3]),e[3]);
        const auto u0=vmulq_n_f32(p.val[0],c[0]);
        const auto u1=vmulq_n_f32(p.val[1],c[1]);
        const auto u2=vmulq_n_f32(p.val[2],c[2]);
        const auto u3=vmulq_n_f32(p.val[3],c[3]);
        const auto r=vaddq_f32(vaddq_f32(t2,t3),vaddq_f32(t0,t1));
        const auto d=vaddq_f32(vaddq_f32(u2,u3),vaddq_f32(u0,u1));
        inside=vcgeq_f32(vaddq_f32(d,r),vdupq_n_f32(0));
        cross=vcgtq_f32(vsubq_f32(r,d),vdupq_n_f32(0));
    }
};
}
#endif
static inline uint32_t V40CullBox(const float* mn,const float* mx,const float* planes,uint32_t mask,uint32_t* out) {
#if defined(__aarch64__)
    if (mask>=8) {
        const m2v40::Box box(mn,mx);
        const uint32_t weights[]={1,2,4,8};
        const auto lanes=vld1q_u32(weights);
        uint32_t any=0,all=1,shift=0;
        while(mask>=8) {
            uint32x4_t inside,cross;
            box.four(planes,inside,cross);
            any |= vaddvq_u32(vandq_u32(cross,lanes)) << shift;
            all &= vminvq_u32(inside)==UINT32_MAX;
            mask>>=4; shift+=4; planes+=16;
        }
        if(mask) {
            uint32_t tail=0;
            all &= M2CullBox(mn,mx,planes,mask,&tail);
            any |= tail << shift;
        }
        *out=any; return all;
    }
#endif
    return M2CullBox(mn,mx,planes,mask,out);
}
static inline uint32_t V40CullBoxAll(const float* mn,const float* mx,const float* planes,int32_t count) {
#if defined(__aarch64__)
    if(count>=4) {
        const m2v40::Box box(mn,mx);
        uint32_t all=1;
        while(count>=4) {
            uint32x4_t inside,cross;
            box.four(planes,inside,cross);
            all &= vminvq_u32(inside)==UINT32_MAX;
            count-=4; planes+=16;
        }
        return all & M2CullBoxAll(mn,mx,planes,count);
    }
#endif
    return M2CullBoxAll(mn,mx,planes,count);
}
