# V82 EdgeProbe

Bound the initial prefix probe to 64 bytes for units up to 32 bytes, complementing V79's exact suffix scan. If the nearby prefix matches, search only the remaining range. Avoid zero-byte comparisons for empty and single-unit ranges. No graphics, GPU transfer bounds, or persistent memory changes.

Local x86-64 g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined: 100,000 randomized comparisons against a scalar reference passed, plus empty and zero-width cases. The probe may add a comparison on unchanged or distant-change workloads; speedup has not been measured. ARM64 and Vulkan regressions await restored Actions quota. CI intentionally skipped.
