#pragma once
namespace m2v145 {
struct Draw {
    bool enabled,reference,depthAttachment,depthTest,depthWrite,stencilTest,stencilWrite;
    bool query,meaningfulCompare,alphaTest,shaderDiscards,shaderWritesDepth,shaderOtherCoverage;
};
// No earlier writes or coverage observations. Preserve alpha rejection,
// color blending, primitive order and the actual depth compare.
constexpr bool early(const Draw& d) {
    return d.enabled && !d.reference && d.depthAttachment && d.depthTest &&
        !d.depthWrite && !d.stencilTest && !d.stencilWrite && !d.query &&
        d.meaningfulCompare && (d.alphaTest || d.shaderDiscards) &&
        !d.shaderWritesDepth && !d.shaderOtherCoverage;
}
}
