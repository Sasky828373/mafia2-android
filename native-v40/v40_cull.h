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
    // Keep the original scalar arithmetic order for up to three remaining
    // planes, using the already calculated center and extent.
    template<bool Reverse> void tail(const float* planes,float& r,float& d) const {
        const float t0=M2Abs(planes[0])*e[0], t1=M2Abs(planes[1])*e[1],
                    t2=M2Abs(planes[2])*e[2], t3=M2Abs(planes[3])*e[3];
        const float u0=planes[0]*c[0], u1=planes[1]*c[1],
                    u2=planes[2]*c[2], u3=planes[3]*c[3];
        if constexpr(Reverse) {
            r=(t3+t2)+(t1+t0);d=(u3+u2)+(u1+u0);
        } else {
            r=(t2+t3)+(t0+t1);d=(u2+u3)+(u0+u1);
        }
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
        auto lanes=vld1q_u32(weights);
        auto allLanes=vdupq_n_u32(UINT32_MAX);
        auto anyLanes=vdupq_n_u32(0);
        unsigned shift=0;
        while(mask>=8) {
            uint32x4_t inside,cross;
            box.four(planes,inside,cross);
            // Each lane contains distinct bit positions for all processed
            // groups. Reduce once, not once for every four planes.
            anyLanes=vorrq_u32(anyLanes,vandq_u32(cross,lanes));
            allLanes=vandq_u32(allLanes,inside);
            lanes=vshlq_n_u32(lanes,4);
            mask>>=4;shift+=4;planes+=16;
        }
        uint32_t any=vaddvq_u32(anyLanes);
        uint32_t all=vminvq_u32(allLanes)==UINT32_MAX;
        // shift can be 32 only when mask has become zero.
        for(;mask;mask>>=1,planes+=4,++shift) {
            float r,d;box.tail<false>(planes,r,d);
            if(0.0f<r-d)any|=uint32_t(1)<<shift;
            if(!(0.0f<=d+r))all=0;
        }
        *out=any;return all;
    }
#endif
    return M2CullBox(mn,mx,planes,mask,out);
}
static inline uint32_t V40CullBoxAll(const float* mn,const float* mx,const float* planes,int32_t count) {
#if defined(__aarch64__)
    if(count>=4) {
        const m2v40::Box box(mn,mx);
        auto allLanes=vdupq_n_u32(UINT32_MAX);
        while(count>=4) {
            uint32x4_t inside,cross;
            box.four(planes,inside,cross);
            allLanes=vandq_u32(allLanes,inside);
            count-=4;planes+=16;
        }
        uint32_t all=vminvq_u32(allLanes)==UINT32_MAX;
        for(;count>0;--count,planes+=4) {
            float r,d;box.tail<true>(planes,r,d);
            if(!(0.0f<=d+r))all=0;
        }
        return all;
    }
#endif
    return M2CullBoxAll(mn,mx,planes,count);
}
