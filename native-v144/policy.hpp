#pragma once
namespace m2v144 {
// Default experimental bundle is deliberately narrower than V24 legacy.
// Explicit user flags still win; never implicitly combine overwrite with batch.
constexpr bool candidate(bool android,bool reference,bool baseline,bool disabled) {
    return android && !reference && !baseline && !disabled;
}
constexpr bool batch(bool android,bool reference,bool baseline,bool disabled,
                     bool explicitBatch,bool explicitOverwrite) {
    return !reference && !explicitOverwrite &&
        (explicitBatch || candidate(android,reference,baseline,disabled));
}
constexpr bool performanceShader(bool android,bool reference,bool baseline,bool disabled,
                                 bool explicitRelaxed,bool explicitPerformance) {
    return !reference && (explicitPerformance ||
        (!explicitRelaxed && candidate(android,reference,baseline,disabled)));
}
}
