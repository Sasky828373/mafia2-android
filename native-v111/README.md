# V111 PathAudit

Follow-up to Copilot's independent transcript and audit F3/F4. V106's direct cached mapping delta requires no separate CPU shadow and hostCached=true. The older V37/V92 shadow-based delta already handles 256–4096 byte same-layout replacements on uncached mappings; V107 adds small deltas. Do not remove the shadow or force a different memory type without device evidence. Opt-in mafia2-vulkan-v111-uniform-path.enable logs bounded first-observed replacement classes (memory class, size class, same layout) to mafia2-vulkan-uniform-path.log. These are path observations, not hit-rate statistics or measured write savings. No changes to uniform data, allocation or synchronization.

Log actual surface currentTransform, supportedTransforms, selected preTransform, extent, requested image count and present mode to mafia2-vulkan-surface.log at swapchain creation on Android. No rotation or presentation policy change. Check these values and SurfaceFlinger composition type before implementing pre-rotation. Android and Khronos describe why correct pre-rotation can reduce compositor work:
https://developer.android.com/games/optimize/vulkan-prerotation
https://docs.vulkan.org/samples/latest/samples/performance/surface_rotation/README.html
Their device examples are not measurements of this port.

Optional mafia2-vulkan-v111-defer-snapshot.enable changes periodic pipeline-cache snapshot interval from 1800 to 7200 frames (15 to 60 seconds at 120 FPS); existing shutdown persistence is unchanged. This can reduce periodic snapshot frequency but may lose more newly generated cache entries on force-stop and cannot prevent shader-compilation stalls. Default remains 1800. Test independently with cacheSnapshotNs and frame-time tails.

Fix conservative graphics reference: explicitly disable omitUnusedColorLoads when exactTileStores is disabled by the V49 reference marker, because V33 otherwise enables it before reference selection. Default rendering and sysmem remain unchanged.

No new device performance claims. Static anchors and synthetic patch fixture checks are not full integration tests. No additional CI run requested.
