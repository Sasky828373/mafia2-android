# V84 ShaderWork

Shader optimization was previously accepted only if the resulting SPIR-V had fewer words. The optional Android experiment accepts up to 25% larger output, using the existing optimizer, validation and driver creation checks. This is a candidate-selection change, not proof of faster shaders. Larger modules can also be slower, use more registers or increase compilation time. Separate cache path avoids mixing decisions with V43. Default policy remains size-reducing only. Enable before process start with mafia2-vulkan-v84-performance-shaders.enable in the renderer working directory; remove to restore default. Existing optimizer passes are unchanged.

CPU: original-only shader cache hits no longer allocate and copy the original words into an output vector; SPIR-V validation and driver checks remain. Cache limits and exact input equality remain. This affects shader creation, not steady-state frame CPU work.

Local C++17 policy test: 786432 exhaustive small size/mode combinations plus maximum-size checks, g++ ASan/UBSan, passed. Full renderer integration, ARM64 and Vulkan tests not run; GPU speed and output not measured. CI intentionally skipped due to quota.
