# V37 RegisterWork

V36 device capture (2026-12-03): 103.6–107.2 FPS in gameplay windows, render CPU up to 6.023 ms, sampled GPU average up to 4.26 ms, app p95 12.375 ms in the last window. Thermal status 0. The sample does not contain GPU utilization counters or prove the cause of the graphics artifacts.

Changes on top of V36:
- ARM64 NEON compares packed uniform registers exactly; unaligned and partial tails remain supported. Up to 32 sparse runs stay sparse rather than forcing the old 12-run full upload. The dense fallback remains.
- Do not poll unrelated older fences for a query that contains only unsubmitted segments. Keep the existing submission, readiness and exact-result logic.
- Reuse the last occlusion query state node per thread under the existing mutex. All deletions invalidate the cache generation; no unsynchronized pointer use.
- No changes to resolution, visual settings, PhysX, frame limit, thermal policy, or driver selection.

CI runs the V36 full renderer/bridge tests and the added byte-exact V37 tests (8192 randomized lengths, sparse fragmentation, rehash and erase). The host test does not execute the ARM64-specific NEON path; device validation remains required. No FPS or utilization improvement is claimed until measured on identical gameplay.

The V36 capture still reports CPU profiling enabled. Compare with the same diagnostic mode and separately with CPU sampling disabled for real performance.
