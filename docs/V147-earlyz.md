# V147 – Early-Z activation for full-quality experimental profile

The V146 candidate enabled early blending only when o.strictEarlyReadDepth was already true. V39 originally required a manual marker, so ordinary V146 candidate builds never selected that path. V147 promotes the same strict, read-only early-depth variant under the existing V144 high-impact experimental profile without changing resolution, dynamic lighting, shader sampling or geometry.

- The existing Vulkan renderer still requires a real depth target, depth test, nontrivial compare, alpha ALWAYS for V39/V58 path, no fragment depth or coverage effects, no active occlusion query, no stencil and **no depth write**. V58 blending uses its original gate and tests.
- Graphical reference disables the feature and V144 baseline disables the new default. Extra `mafia2-v147-no-read-depth.enable` opt-out for isolated comparison. No automatic change to V145 alpha-test path, which requires separate hardware validation.
- V48/V58/V59 GPU pixel/coverage regression guards remain mandatory. Independent V147 8-case policy test. New quick CI runs no-secret source tests before expensive complete build.
- The new fork `madariss5/mafia2-android` currently cannot be written through the connected GitHub account. This patch is staged on source-side transfer branch with an open PR to the new fork if permitted. Full Android build only runs after the PR is merged and workflow enabled in the fork. Any big GPU utilization reduction still needs same-scene device A/B on Adreno 840; no percent claimed.

Reference: BO2 Xbox360 Android native early Z under read-only depth constraints, and NFS MW GPU work reduction. Unlike some BO2 shortcuts, lighting and PCF remain unchanged.
