# V50 StreamingPaths

Based on V49 GraphicsDebug. All previous optimizations and diagnosis controls remain. No new GPU rendering-policy change while the reported flickering has not yet been isolated.

The earlier CPU sampling identified HostPath among recurring native samples. Normalize now uses a single output string and backtracking at separators instead of a vector of temporary strings. HostPath tries one exact complete-path stat when there is more than one component. If that succeeds, there is no need to stat every intermediate directory individually. Missing files, different case and unsuccessful probes retain the original MatchCase traversal. Language redirect and save directories are untouched. No filesystem results are cached; this is not a read-ahead or decompression change. On a correct four-component path, the resolution probe count drops from four to one; subsequent caller I/O is unchanged. On fallback paths it can add one failed probe.

D3D wrapper creation uses a transparent comparator for interface names, avoiding temporary string construction. No change to object lifetime, locking or draw calls.

Locally executed the same path helper and reference test with C++17 -O2 -Wall -Wextra -Werror -fsanitize=undefined: 200000 randomized path normalization cases and exact/missing/mixed-case resolver tests passed. The test resolver uses modeled filesystem callbacks, not a physical Android filesystem. CI repeats these checks on host and ARM64 QEMU. Actual smartphone streaming, FPS, heat and utilization improvements remain to be measured.