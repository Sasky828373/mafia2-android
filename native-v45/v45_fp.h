#pragma once
#include "runtime_fp.h"
#include <stdint.h>
#include <string.h>

/* The original guest x87 model stores double precision. Keep this model
 * and its host-rounding semantics; no fast-math, FTZ or precision changes. */
static inline double V45_round(double v,unsigned rc) {
#if defined(__aarch64__)
    double r;
    switch(rc&3u) {
    case 1: __asm__("frintm %d0, %d1" : "=w"(r) : "w"(v)); break;
    case 2: __asm__("frintp %d0, %d1" : "=w"(r) : "w"(v)); break;
    case 3: __asm__("frintz %d0, %d1" : "=w"(r) : "w"(v)); break;
    default: __asm__("frinti %d0, %d1" : "=w"(r) : "w"(v)); break;
    }
    return r;
#else
    switch(rc&3u) {
    case 1:return floor(v);
    case 2:return ceil(v);
    case 3:return trunc(v);
    default:return nearbyint(v);
    }
#endif
}
static inline double V45_X87RoundRC(const Ctx* c,double v) {
    return V45_round(v,c->fpu_cw>>10);
}
static inline int16_t V45_X87ToInt16(const Ctx* c,double v) {
    double r=V45_X87RoundRC(c,v);
    return (r>=-32768.0 && r<=32767.0)?(int16_t)r:INT16_MIN;
}
static inline int32_t V45_X87ToInt32(const Ctx* c,double v) {
    double r=V45_X87RoundRC(c,v);
    return (r>=-2147483648.0 && r<=2147483647.0)?(int32_t)r:INT32_MIN;
}
static inline int64_t V45_X87ToInt64(const Ctx* c,double v) {
    double r=V45_X87RoundRC(c,v);
    return (r>=-9223372036854775808.0 && r<9223372036854775808.0)?(int64_t)r:INT64_MIN;
}
static inline int32_t V45_RecompRoundToInt(double v) {
    double r=V45_round(v,0);
    return (r>=-2147483648.0 && r<=2147483647.0)?(int32_t)r:INT32_MIN;
}
static inline int64_t V45_RecompRoundToInt64(double v) {
    double r=V45_round(v,0);
    return (r>=-9223372036854775808.0 && r<9223372036854775808.0)?(int64_t)r:INT64_MIN;
}
/* Canonical extended values produced by double->extended contain 11
 * zero low mantissa bits. In this exact representable normal range,
 * rebuilding IEEE binary64 bits replaces ldexp without rounding.
 * Noncanonical mantissas and special/exponent-edge values keep the
 * original arithmetic and host rounding. No speculative extra reads. */
static inline double V45_decode80(uint64_t m,uint16_t se) {
    const unsigned e=se&0x7fffu;
    if(e>=15361u && e<=17406u && (m>>63) && !(m&2047u)) {
        const uint64_t bits=((uint64_t)(se>>15)<<63) |
            ((uint64_t)(e-15360u)<<52) | ((m>>11)&0x000fffffffffffffull);
        double v;memcpy(&v,&bits,8);return v;
    }
    double v;
    if(e==0 && m==0)v=0.0;
    else if(e==0x7fff)v=(m<<1)?NAN:INFINITY;
    else v=ldexp((double)m,(int)e-16383-63);
    return (se>>15)?-v:v;
}
static inline void V45_encode80(double v,uint64_t* mantissa,uint16_t* signexp) {
    uint64_t bits;memcpy(&bits,&v,8);
    const unsigned e=(unsigned)((bits>>52)&2047u);
    const uint64_t frac=bits&0x000fffffffffffffull;
    uint16_t se=(bits>>63)?0x8000:0;
    uint64_t m=0;
    if(e && e<2047u) {
        se|=(uint16_t)(e+15360u);
        m=(frac|0x0010000000000000ull)<<11;
    } else if(e==2047u) {
        se|=0x7fff;
        m=frac?0xc000000000000000ull:0;
    } else if(frac) {
        /* Normalize a double subnormal with the same exponent and
         * exact integer significand as the old frexp/ldexp pair. */
        const unsigned shift=(unsigned)__builtin_clzll(frac);
        m=frac<<shift;
        se|=(uint16_t)(16383-1074+63-(int)shift);
    }
    *mantissa=m;*signexp=se;
}
static inline double V45_RecompLoadF80(uint32_t a) {
    uint64_t m=R64(a);uint16_t se=R16(a+8);
    return V45_decode80(m,se);
}
static inline void V45_RecompStoreF80(uint32_t a,double v) {
    // V45 CI detected a special-value representation mismatch (infinity).
    // Only the verified ordinary finite-normal encoding uses the fast path.
    // Preserve the original routine for zeros, subnormals, infinities and NaNs.
    uint64_t bits;memcpy(&bits,&v,8);
    const unsigned exponent=(unsigned)((bits>>52)&2047u);
    if(!exponent || exponent==2047u) {
        RecompStoreF80(a,v);
        return;
    }
    uint64_t m;uint16_t se;
    V45_encode80(v,&m,&se);
    W64(a,m);W16(a+8,se);
}
#if defined(M2V45_REMAP) && defined(__aarch64__)
#define X87RoundRC V45_X87RoundRC
#define X87ToInt16 V45_X87ToInt16
#define X87ToInt32 V45_X87ToInt32
#define X87ToInt64 V45_X87ToInt64
#define RecompRoundToInt V45_RecompRoundToInt
#define RecompRoundToInt64 V45_RecompRoundToInt64
#define RecompLoadF80 V45_RecompLoadF80
#define RecompStoreF80 V45_RecompStoreF80
#endif
