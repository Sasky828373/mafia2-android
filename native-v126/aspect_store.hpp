#pragma once
#include <cstdint>
namespace m2v126 {
struct Stores {bool depth=false, stencil=false;};
inline constexpr Stores select(bool eligible,bool packedStencil,bool withStencil,
                               bool keepDepth,bool keepStencil,
                               bool depthWritten,bool stencilWritten) {
    // Match V33's original conservative preserved-aspect contract.
    // Extend it only when the packed attachment has both aspects active.
    if(!eligible || !keepDepth || (packedStencil&&!keepStencil))return {};
    if(depthWritten||stencilWritten) {
        if(!packedStencil||!withStencil)return {};
        return {!depthWritten,!stencilWritten};
    }
    return {true,packedStencil&&withStencil};
}
}
