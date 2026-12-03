#pragma once
#include <cstdint>
namespace m2v90 {
struct ShadowGate {
    bool cleared=false;
    void reset() noexcept { cleared=false; }
    void record(bool enabled,bool shadow,bool success,bool fullDepth,bool farDepth,bool matchedTarget) noexcept {
        cleared=enabled && shadow && success && fullDepth && farDepth && matchedTarget;
    }
    bool skip(bool enabled,bool shadow) const noexcept {return enabled && shadow && cleared;}
};
inline bool fullViewport(std::uint32_t x,std::uint32_t y,std::uint32_t w,std::uint32_t h,
                         std::uint32_t dw,std::uint32_t dh) noexcept {
    return dw && dh && !x && !y && w==dw && h==dh;
}
}
