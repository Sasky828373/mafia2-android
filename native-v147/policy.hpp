#pragma once
namespace m2v147 {
// Earlier passes must still prove that a draw is read-only, depth-tested,
// non-stencil, non-query and has no fragment depth/coverage side effects.
// This helper changes ONLY the explicit Android option, not eligibility.
inline constexpr bool enableReadDepth(bool explicitMode, bool performanceMode,
                                       bool referenceMode) {
    return !referenceMode && (explicitMode || performanceMode);
}
}
