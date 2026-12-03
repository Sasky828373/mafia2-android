# V48 NativeWork

V48 retains all V39–V47 changes including the corrected V45 special-value fallback. It targets actual Vulkan work rather than new CPU instruction helpers.

* Enable the already implemented V39 narrow early-depth path for normal Android operation. It excludes depth-writing, blending, stencil, alpha-test/discard, coverage/depth-output shaders, and active occlusion queries. The broader V24 shader/attachment optimizations remain disabled. The existing opaque_early_depth_draws statistic includes these strict selections.
* Independently enable exact repeated attachment-clear elimination, using the existing identical value/aspect and rectangle-containment checks. Real draws and pass begins invalidate prior clears. This does not enable draw batching.
* Deduplicate sampled target transition requests and resolve through the existing exact hot texture metadata cache, retaining all image definition checks and actual barriers.

Reference markers (in the game's files folder, restart required): mafia2-vulkan-v48-reference-depth.enable and mafia2-vulkan-v48-reference-clears.enable. These disable the new defaults without reducing graphics quality. No new resolution, texture, physics, frame cap, thermal or driver changes.

CI runs the existing Vulkan software-driver tests plus a new actual optimized/reference pixel comparison, exact occlusion sample count, depth-replacement shader and intervening-draw invalidation. All inherited tests stay enabled. This can reduce fragment work and avoid redundant clear commands if the workload uses these paths. Actual Adreno utilization, frame pacing, artifact status and FPS require same-scene phone testing. Do not equate selected early-depth draws with measured savings or claim very low utilization without measurements.