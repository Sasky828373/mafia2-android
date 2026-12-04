#pragma once
namespace m2v148 {
constexpr bool candidate(bool enabled,bool noColor,bool opaqueAlphaOnly,bool depthOrStencilWrite){
    return enabled && !depthOrStencilWrite && (noColor || opaqueAlphaOnly);
}
}
