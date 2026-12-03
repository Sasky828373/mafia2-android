# V86 DirectGeometry

CPU/bandwidth: expand the existing direct guest geometry allocation API to 16 MiB. The bridge retains the 2 MiB limit by default; the optional mafia2-vulkan-v86-large-direct.enable marker enables up to 16 MiB under the same 96 MiB aggregate budget. Allocation failures retain the ordinary vector path. No new persistent duplicate buffer; existing guest storage eliminates the mirror allocation/copy where applicable. Larger guest allocations can increase arena fragmentation, so device validation is required.

GPU: recognize exact explicitly supplied full rectangles as well as null rectangles in the existing V31 repeated-copy pass-preservation gate. All attachment overlap, pending clear, query, dimensions, format, revision and original renderer checks remain. No change to actual copy execution when a check fails. Benefit depends on frequency of redundant full copies; no game measurements.

Local x86-64 g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 100000 randomized rectangle and budget cases passed, plus boundary checks. Full private renderer/host integration and Vulkan tests not executed. CI intentionally skipped. V83 host patch also corrected to accept existing secondary-before-compact lookup ordering rather than fail on the original sequence.
