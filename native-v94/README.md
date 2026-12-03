# V94 QueueMemory

Research: Dolphin VertexManagerBase schedules command-buffer kicks based on CPU access/copy work rather than treating every draw as a submission boundary; Vita3K's 2024 progress report describes direct memory mapping to avoid copies; RPCS3's VKGSRender and xemu Vulkan performance documentation describe the costs of breaking passes and synchronization. These are architectural precedents, not imported code or performance guarantees.

Sources:
- https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/VideoCommon/VertexManagerBase.cpp
- https://vita3k.org/blog/2024-07-31-3-years-Progress-Report
- https://github.com/RPCS3/rpcs3/blob/master/rpcs3/Emu/RSX/VK/VKGSRender.cpp
- https://github.com/Mainkill1/xemu/wiki/Vulkan-Performance

V94 keeps the existing 256-draw threshold and independent query progress by default. Choose exactly one marker before launch: mafia2-vulkan-v94-batch512.enable, mafia2-vulkan-v94-batch1024.enable or mafia2-vulkan-v94-demand-submit.enable (no discretionary early submission, but real query-driven early submissions remain). Existing single-submit marker has priority and disables both, as before. Graphics reference retains the original threshold unless the single-submit marker is present. No barriers, fences, queries or pass correctness checks removed. Larger batches can reduce driver work but can also reduce CPU/GPU overlap or increase latency. Measure separately.

Reuse of completed host-cached geometry spares extends from 1 MiB to 16 MiB only when the existing V83 large-geometry marker is enabled. Exact 16 KiB block rejection for large ranges feeds the same existing changedGeometryBlocks routine and upload/lifetime path. No new memory budget, graphics setting, shader or FPS limit. This may add CPU comparisons for frequently changing large buffers.

Executed x86-64 local g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 32 policy combinations, 256 randomized spare reconstructions, boundary checks and synthetic 4 MiB example: 512 bytes emitted and 32768 bytes leaf-scanned. Test uses a stand-in 256-byte leaf scanner; not production renderer or GPU measurements. Full Vulkan/ARM64/device verification pending. CI intentionally skipped due to quota. No 10% GPU or CPU reduction established.
