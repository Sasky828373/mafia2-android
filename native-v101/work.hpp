#pragma once
#include <cstdint>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
namespace m2v101 {
struct Gains {float left,right;};
struct GainCache {
    bool valid=false;
    int32_t volume=0,pan=0;
    Gains value{};
    template<class Gain> Gains get(int32_t v,int32_t p,bool cacheable,Gain gain) {
        if(cacheable && valid && v==volume && p==pan)return value;
        const float g=gain(v);
        const Gains next{g*(p>0?gain(-p):1.0f),g*(p<0?gain(p):1.0f)};
        if(cacheable){volume=v;pan=p;value=next;valid=true;}
        return next;
    }
};
// Multiply in parallel; the serial additions/subtractions retain the
// original rounding and accumulation order. Compile without contraction.
inline float forward(const float* w,const float* b) {
    float d[8];
#if defined(__aarch64__)
    for(int k=0;k<16;k+=8){
        const auto p=vmulq_f32(vld1q_f32(w+k),vld1q_f32(b+k));
        const auto q=vmulq_f32(vld1q_f32(w+k+4),vld1q_f32(b+k+4));
        vst1q_f32(d+k/2,vsubq_f32(vuzp1q_f32(p,q),vuzp2q_f32(p,q)));
    }
#else
    for(int k=0;k<16;k+=2)d[k/2]=w[k]*b[k]-w[k+1]*b[k+1];
#endif
    float s=0;for(float x:d)s+=x;return s;
}
inline float backward(const float* w,const float* b) {
    float d[16];
#if defined(__aarch64__)
    for(int k=0;k<16;k+=4){
        auto x=vrev64q_f32(vld1q_f32(w-2-k));
        x=vextq_f32(x,x,2);
        vst1q_f32(d+k,vmulq_f32(x,vld1q_f32(b+k)));
    }
#else
    for(int k=0;k<16;++k)d[k]=w[1-k]*b[k];
#endif
    float s=0;for(float x:d)s-=x;return s;
}
}
