# V105 FullQuality

Device log V104 (2026-12-04): TU_DEBUG=sysmem, PurpleVK, 120 Hz, 983–1339 descriptor binds/frame, 104–189 query polls/frame, up to 1078 KiB uniform data/frame and 25.91 ms pipeline creation. Sysmem-only eliminated the user's reported flicker and stutter. It remains enabled on Adreno840v2 by the prior V49 integration. UBWC is not forcibly disabled.

Restore Android default game_detail=2 and texture_skip_mips=0. High detail restores AO, shadows, geometry and the original cloth solver iterations when no explicit overrides exist. Existing INI settings take precedence; use tools/restore_full_quality.sh to update those. Quality restoration increases GPU/RAM requirements and may initially reduce FPS.

Expand exact material descriptor hot-cache from 128 entries to 512 and uniform descriptor hot-cache from 128 to 256. Full key equality, ownership, Vulkan binding semantics and invalidation are unchanged. Extra bounded RAM for these caches. Replace the one-entry query state accelerator with 32 exact generation-checked slots under the same mutex. Real query results and submission logic are unchanged. Increase the existing bounded SPIR-V cache from 8 to 16 MiB (up to 8 MiB more cached payload; unchanged format and validation), which may help repeat visits if the old limit was reached. It does not precompile Vulkan pipelines or prove faster rendering. V93 and V94 experiments remain opt-in. No reductions in graphics quality.

Tests added to CI; full ARM64 integration and real-world speedup pending. No measured claim of lower utilization or sustained 120 FPS.

Local x86-64 test executed using the V105 query helper and the existing V47/V66 cache algorithms: g++ C++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie. All 300,000 loop iterations completed; synthetic 300-material sequence hot hits 6,657 -> 68,937 out of 100,000 accesses. This is a deliberately constructed locality test, not a game trace, a wall-clock benchmark or a measured reduction in Vulkan binds. ARM64 and full cumulative source integration still pending.
