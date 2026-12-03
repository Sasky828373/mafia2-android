# V80 RegisterPairs

Use paired 64-bit NEON equality lanes instead of per-register byte reductions to form the exact four-bit shader register dirty mask. Same data, same upload policy, no changes to shaders or graphics. x86-64 fallback locally passed 65,536 randomized cases (all masks and 32 offsets) under ASan/UBSan. The ARM64 NEON branch requires the mandatory QEMU test; game performance not measured.

V78/V79 failed with no job steps and unavailable logs (BlobNotFound). V79 retry requested separately. Add an early public C++ preflight before private input and engine work for V78/V79/V80; preserve all existing ARM64 and Vulkan regressions. This improves failure isolation but is not a verified fix for the unknown runner/build failure.
