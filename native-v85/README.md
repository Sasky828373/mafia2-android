# V85 BufferReuse

CPU: 128-byte summary of known-full 64-handle blocks, covering the first 65536 handles. Skip a block only after an exact scan proved it full under the existing mutex. Closing an occupied slot invalidates that block. Preserve lowest-free semantics and fallback for larger indices. Integration deliberately skips this optimization if a conservative source mutation audit fails; actual private runtime not available locally.

GPU: widen dynamic spare admission to 1–16 MiB when dirty bytes are at most a quarter of the buffer, only with V83's optional large geometry marker. Preserve existing global spare budget and lifetime/synchronization checks. Can consume more of that existing budget, and benefit depends on actual large dynamic buffer reuse. No change to graphics or FPS cap.

Local g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 100000 randomized handle searches against std::find, dense block tests, invalidation and spare bound checks passed. Synthetic 65536 occupied slots: first scan 65536 occupancy reads, second scan zero. Not a game benchmark. Full build, GPU validation and device profiling pending. CI intentionally skipped.
