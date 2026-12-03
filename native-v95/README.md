# V95 NativeLookup

Research:
- PPSSPP: https://github.com/hrydgard/ppsspp/blob/master/GPU/Vulkan/DrawEngineVulkan.cpp — dirty-state pipeline selection and direct pushbuffer decoding.
- N64ModernRuntime: https://github.com/N64Recomp/N64ModernRuntime
- N64Recomp: https://github.com/N64Recomp/N64Recomp — direct calls and indirect lookup.
- Khronos: https://docs.vulkan.org/samples/latest/samples/performance/descriptor_management/README.html
- Khronos: https://docs.vulkan.org/samples/latest/samples/performance/command_buffer_usage/README.html
- Arm: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/vulkan-mobile-best-practices-and-management
- Qualcomm: https://www.qualcomm.com/developer/blog/2025/08/optimize-performance-and-graphics-for-adreno-gpu-low-power-gaming

Original implementation. CPU: cache the stable allocated chunk pointer of the permanent native D3D object table, thread-local, without caching mutable object pointers. Preserve acquire loads of individual slots and size checks, including dead slots. Lifetime/source guards apply. GPU driver CPU path: retain two exact recent pipeline selections per program instead of one; exact key comparison and original map fallback, no shader or command changes. Adds one key/binding per program; if explicit pipeline erasure is found, the renderer patch keeps V23. Can be slower with many non-repeated keys or extra cache footprint. Neither change reduces GPU shader execution directly. Prior GPU work remains, including V94 submission experiments. No graphics, FPS or driver changes.

Actual local x86-64 g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 100000 live slot checks, 100000 randomized pipeline lookups, 100000 alternating pipeline hits, and zero repeated chunk-pointer loads for a warmed same-chunk sequence. These are isolated synthetic tests, not an actual Android CPU/GPU benchmark; no whole-renderer compile or device tests. CI deliberately skipped due to quota. No 10% reduction claim.
