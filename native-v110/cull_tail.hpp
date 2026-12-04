#pragma once
#include <cstdint>
#include <cstring>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif
#if defined(__clang__)
#pragma clang fp contract(off)
#elif defined(__GNUC__)
#pragma GCC optimize("fp-contract=off")
#endif
namespace m2v110 {
struct Masks { unsigned inside,cross; };
inline float absBits(float f){
    std::uint32_t b;
    std::memcpy(&b,&f,4);b&=0x7fffffffu;
    std::memcpy(&f,&b,4);return f;
}
template<bool Reverse>
inline Masks two(const float* c,const float* e,const float* p){
#if defined(__aarch64__)
    // Exactly eight floats, no read beyond the final two planes.
    const auto v=vld4_f32(p);
    const auto t0=vmul_n_f32(vabs_f32(v.val[0]),e[0]);
    const auto t1=vmul_n_f32(vabs_f32(v.val[1]),e[1]);
    const auto t2=vmul_n_f32(vabs_f32(v.val[2]),e[2]);
    const auto t3=vmul_n_f32(vabs_f32(v.val[3]),e[3]);
    const auto u0=vmul_n_f32(v.val[0],c[0]);
    const auto u1=vmul_n_f32(v.val[1],c[1]);
    const auto u2=vmul_n_f32(v.val[2],c[2]);
    const auto u3=vmul_n_f32(v.val[3],c[3]);
    const auto r=Reverse?vadd_f32(vadd_f32(t3,t2),vadd_f32(t1,t0)):
                         vadd_f32(vadd_f32(t2,t3),vadd_f32(t0,t1));
    const auto d=Reverse?vadd_f32(vadd_f32(u3,u2),vadd_f32(u1,u0)):
                         vadd_f32(vadd_f32(u2,u3),vadd_f32(u0,u1));
    const auto i=vcge_f32(vadd_f32(d,r),vdup_n_f32(0.f));
    const auto x=vcgt_f32(vsub_f32(r,d),vdup_n_f32(0.f));
    return {unsigned(vget_lane_u32(i,0)!=0)|(unsigned(vget_lane_u32(i,1)!=0)<<1),
            unsigned(vget_lane_u32(x,0)!=0)|(unsigned(vget_lane_u32(x,1)!=0)<<1)};
#else
    Masks out{};
    for(unsigned j=0;j<2;++j,p+=4){
        const float t0=absBits(p[0])*e[0],t1=absBits(p[1])*e[1],
                    t2=absBits(p[2])*e[2],t3=absBits(p[3])*e[3];
        const float u0=p[0]*c[0],u1=p[1]*c[1],u2=p[2]*c[2],u3=p[3]*c[3];
        const float r=Reverse?(t3+t2)+(t1+t0):(t2+t3)+(t0+t1);
        const float d=Reverse?(u3+u2)+(u1+u0):(u2+u3)+(u0+u1);
        out.inside|=unsigned(0.f<=d+r)<<j;out.cross|=unsigned(0.f<r-d)<<j;
    }
    return out;
#endif
}
}
