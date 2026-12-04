#pragma once
#include <cstdint>
namespace m2v129 {
inline constexpr bool opaqueAlphaNoOutput(bool soleTarget,bool opaqueBackbuffer,
    std::uint32_t colorMask,bool depthOrStencilWrite) {
    // Limit this bridge fast path to the established opaque backbuffer
    // case; the backend still independently verifies all actual targets.
    return soleTarget && opaqueBackbuffer && colorMask==8u && !depthOrStencilWrite;
}
}
