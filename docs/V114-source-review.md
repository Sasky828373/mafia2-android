# V114 DescriptorAudit
Parent 3628b19699926709b50738a4be5f60ee62333974. Continues V113's source review. No visual settings, frame cap, UBWC policy, or queue submission changes.

## Findings
- V18 renderer wait(): each eligible retired descriptor triggered its own driver call after the existing fence/serial check. V114 groups consecutive eligible sets from the same pool in a fixed 32-entry stack batch. The original filter and release order remain. Flush before retired textures/meshes are destroyed.
- releaseUploadPage(): V47 hot-cache invalidation stays first; only matching page descriptors are removed. Flush before freeing the upload buffer. No new allocations in batching.
- forgetTextureDescriptors(): immediate and deferred paths still retain their existing handling; no additional change until its lifetime and cache invalidation paths are exercised.
- Exception cleanup after failed descriptor allocation remains single-free. Do not mix it with normal retirement.
- Cross-checked the V22–V113 selected renderer patch scripts for later descriptor retirement changes. Exact anchor checks prevent applying to unexpected cumulative source. Original V47 page cache invalidation is preserved.
- Vulkan requires completed references, matching pool, individual-free flag and external synchronization: https://docs.vulkan.org/refpages/latest/refpages/source/vkFreeDescriptorSets.html . Existing single-free calls already depend on those conditions; batching does not weaken them.
- Synthetic example: 128 eligible sets from one pool, previously 128 API calls, now 4 (96.875% fewer calls). For mixed alternating pools the reduction may be zero. No claim that descriptor work or GPU load decreases by the same percentage.
- V113 actual 100 keyboard mappings: DIK 0x45 has two aliases (NumLock/Pause); full all-up polling compares 10,000 old entries vs 102 new matching entries. Regression preflight completed successfully.
- V114 test covers randomized pool switches, eligibility, order, empty flush, bounded count; CI also runs existing Vulkan software-renderer regression. Real Adreno driver timing and lifetime validation remain necessary.
- Remaining audit: entire manually reviewed source coverage incomplete, generated engine and proprietary driver not fully accessible; investigate descriptor allocation frequency, fragment work, compositor transform and texture-transfer traffic with device traces. No forced GPU experiment on the known-good sysmem configuration.
