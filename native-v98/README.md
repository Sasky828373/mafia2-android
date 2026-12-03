# V98 CPU Extreme

Two CPU-only hot-path changes. Cache definitive misses in the immutable native function table using 1 KiB thread-local exact tags, after the positive caches and before the full compact/hash probe. Only cache absence; still follow dynamic thunks and resolve imports as before. No negative caching of mutable IAT, guest code, imports or indirect call-site state. Keep zero target handling and both existing lookup paths.

Coalesce repeated kernel wait notification requests under the existing kernel mutex until the waiting thread rechecks its predicate. Do not select only one of multiple distinct waiters; all eligible threads retain notification. The predicate still runs after waking and on timeout; existing V97 APC direct notifications remain separate. No altered wait timeout, game speed, graphics, PhysX or audio quality.

Actually executed x86-64 local g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie -pthread: 100000 randomized exact lookup decisions, 100000 identical negative lookups (one reference probe), 100000 wake requests in groups of ten (10000 notifications), and 1000 actual threaded handoffs passed. These are isolated synthetic cases, not Mafia II utilization measurements. ARM64 and full build not executed. No 10% CPU reduction claim. Prior optimizations retained; CI deliberately skipped.

## Research register (23 distinct technical documents/project pages)
Source review: relevant approaches and decisions, not imported code or a claim that external benchmarks transfer to this game.

1. Android ADPF: https://developer.android.com/games/optimize/adpf — scheduling and power hints, not a CPU-work saving by itself.
2. Android ADPF best practices: https://developer.android.com/games/optimize/adpf/best-practices-adpf — long thermal tests.
3. Android Simpleperf: https://developer.android.com/ndk/guides/simpleperf — sampling native CPU hotspots.
4. Clang User Manual: https://clang.llvm.org/docs/UsersManual.html — PGO requires actual representative profiles.
5. Clang ThinLTO: https://clang.llvm.org/docs/ThinLTO.html — existing build already uses ThinLTO.
6. LLVM PGO: https://llvm.org/docs/HowToBuildWithPGO.html — compiler profile workflow, not an actual game profile.
7. Arm SIMD: https://developer.arm.com/servers-and-cloud-computing/arm-simd — prior exact NEON paths; do not assume further vectorization without hotspots.
8. Arm BOLT: https://learn.arm.com/learning-paths/servers-and-cloud-computing/bolt-merge/how-to-1/ — code locality after profiling; no blind post-link rewrite.
9. NVIDIA CPU API best practices: https://developer.nvidia.com/blog/advanced-api-performance-cpus/ — task balancing and CPU driver costs.
10. PhysX 3.3.4 best practices: https://nvidiagameworks.github.io/PhysX/3.3/PhysXGuide/Manual/BestPractices.html — thread count is workload-specific; no physics setting change.
11. PhysX current best practices: https://nvidia-omniverse.github.io/PhysX/physx/5.8.0/docs/BestPractices.html — newer API concepts, not drop-in for Mafia II's older SDK.
12. mimalloc technical overview: https://microsoft.github.io/mimalloc/index.html — locality and sharding.
13. mimalloc research: https://www.microsoft.com/en-us/research/publication/mimalloc-free-list-sharding-in-action/ — allocator contention; guest allocator cannot be swapped blindly.
14. jemalloc manual: https://jemalloc.net/jemalloc.3.html — bounded thread caches; no guest allocator replacement.
15. libdeflate: https://github.com/ebiggers/libdeflate — optimized whole-buffer decompression; not a streaming zlib ABI replacement.
16. zlib-ng: https://github.com/zlib-ng/zlib-ng — SIMD and checksums; prior V35/V62/V74 already target DEFLATE.
17. N64Recomp source: https://github.com/N64Recomp/N64Recomp/blob/main/src/recompilation.cpp — direct vs indirect calls; motivate exact lookup path.
18. N64ModernRuntime: https://github.com/N64Recomp/N64ModernRuntime — host runtime separation.
19. XenonRecomp: https://github.com/hedge-dev/XenonRecomp — AOT and native hooks.
20. PPSSPP Vulkan draw engine: https://github.com/hrydgard/ppsspp/blob/master/GPU/Vulkan/DrawEngineVulkan.cpp — dirty-state reuse.
21. Dolphin vertex manager: https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/VideoCommon/VertexManagerBase.cpp — batching.
22. Khronos Vulkan descriptor/buffer management: https://docs.vulkan.org/samples/latest/samples/performance/descriptor_management/README.html — existing descriptor caches.
23. Khronos command buffer usage: https://docs.vulkan.org/samples/latest/samples/performance/command_buffer_usage/README.html — existing V94 submission modes.

Additional: Vulkan profiling https://github.khronos.org/Vulkan-Site/guide/latest/profiling.html ; pipeline management https://docs.vulkan.org/samples/latest/samples/performance/pipeline_cache/README.html ; constant data https://github.khronos.org/Vulkan-Site/samples/latest/samples/performance/constant_data/README.html .

Next: profile same gameplay at fixed frame rate on device; rank actual CPU time and wait contention before adding new PhysX/audio/animation algorithms. No changes to those algorithms in V98.
