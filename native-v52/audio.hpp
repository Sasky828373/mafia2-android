#pragma once
#include <cmath>
#include <cstdint>
namespace m2v52 {
inline std::int16_t clamp(long r) {
    return static_cast<std::int16_t>(r>32767?32767:r< -32768?-32768:r);
}
inline std::int16_t clip(float v,double scale) {
    const double x=double(v)*scale;
#if defined(__aarch64__)
    // Fast path only for safely representable rounded integer results.
    // FRINTX respects the current FPCR rounding mode and reports inexact.
    // Keep libc behavior for NaN, infinity and very large values.
    if(x>=-2147483648.0 && x<=2147483647.0) {
        double rounded;
        std::int32_t r;
        __asm__ volatile("frintx %d0, %d2\n\tfcvtzs %w1, %d0"
                         : "=&w"(rounded), "=r"(r) : "w"(x));
        return clamp(r);
    }
#endif
    return clamp(std::lrint(x));
}
}
