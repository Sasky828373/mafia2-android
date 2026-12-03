# V38 GeometryDepth

V37 gameplay last window: 109.5 FPS, CPU 5.838 ms, sampled GPU average 3.94 ms, p95 12.375 ms, thermal status 0. 511 of 1120 intervals exceed 8.83 ms. The route and draw counts differ from V36; no improvement claim.

- Skip fragment execution only when ALL bound color masks are zero, alpha comparison is ALWAYS, and the translated shader has no depth or coverage effects. Unlike V24 this does not remove any attachment or simplify a coverage shader. CI compares pixels and exact occlusion counts against the strict reference.
- A bounded, cheap interior probe selects exact changed-block detection for sparse geometry even when both ends change. Never rely on the probe for equality; existing byte-exact range code and dense fallback remain. No scan of write-combined memory.
- Thread-private primary indirect dispatch cache: avoid cross-core writes to the shared 32 KiB L1. Shared secondary and exact immutable fallback retained. Cost: up to 32 KiB TLS per participating thread.
- No changes to user graphics, resolution, PhysX, thermals, driver, or FPS limit.

Reference markers (restart required): mafia2-vulkan-v38-reference-fragment.enable and mafia2-vulkan-v38-reference-geometry.enable. The existing diagnostic full marker/CPU sampling still adds overhead. Device FPS and graphics regression not yet measured. V38 CPU tests supplement previous full Vulkan software-driver tests.
