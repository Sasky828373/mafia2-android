# V81 HotRegions

Promote validated exact or contained copy hits to the front of the V75 four-entry history, so a hot region survives a subsequent cold insertion. No additional cache entries, no changes to source/destination revision checks, overlap invalidation, graphics settings or synchronization. Reference marker: mafia2-vulkan-v81-reference-promotion.enable. Promotion copies at most three existing records plus the hit, so benefit depends on reuse patterns and may be neutral or negative for some workloads.

Local x86-64 C++ test with -O2 -Wall -Wextra -Werror -fsanitize=address,undefined passed all 120 reorder cases and the hot-region retention case. Mandatory Vulkan readback regression is integrated but not yet run. No measured game FPS or GPU-load improvement. CI skipped deliberately while GitHub Actions quota is exhausted. V78-V80 remain pending full build verification.
