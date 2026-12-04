# V107 RenderWork

Extend exact partial updates to 32–255 byte completed persistent uniform slots with the same layout, either with a separate CPU shadow or CPU-cached mapping. Retain the old allocation, fences, layout, and counters. No GPU reads from write-combined memory. Graphics reference retains the original path. Compare all bytes including padding, write only dirty 16-byte runs, coalesce adjacent dirty registers. V106 larger uniform logic unchanged. This may reduce writes, not shader instruction count; dense changes can cost additional CPU.

Use four independent hash accumulators for V22's in-memory shared Vulkan shader modules and V26's canonical D3D shader IDs. Exact input comparisons remain mandatory; disk cache hashes and formats unchanged. No shader precision, rendering state, image quality, timing, or query result changes. No measured hash latency or device gain.

Local x86-64 g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 100000 exact small uniform updates, 20000 shader lookup cases completed. Synthetic single-register example 128 -> 16 bytes, not a game benchmark. ARM64 and full renderer integration pending. The existing independent V89 depth-vertex/read-only-depth and V94 submission experiments remain opt-in for device comparisons, not enabled by this version. Sysmem and full-quality V105 defaults retained.
