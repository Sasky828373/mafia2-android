# V110 NativeCull

Extend V40's native ARM64 frustum culling to process two remaining planes in parallel, including two/three-plane calls. Existing four-plane groups and the final one-plane tail remain unchanged. The two-lane path loads exactly eight floats, preserves the original sum order, ordered comparisons (NaNs), crossing-bit positions and no-FMA policy. No early-out or omitted plane evaluation; V99's optional early-out remains independent. The baseline source comments identify culling as a historical CPU hotspot; no current device profile proves its share.

The helper has a 200000-case differential regression with extreme floating-point inputs, including NaNs and signed zero. CI compiles both host and ARM64 tests. ARM64 SIMD and full cumulative integration are pending until the next build. No changes to rendering quality, resolution, shadows, AO or sysmem. This is a CPU optimization, not a claimed GPU load reduction. Existing V108 GPU experiments remain separate.

V109 continues on its immutable build commit. V110 does not start a parallel build.
