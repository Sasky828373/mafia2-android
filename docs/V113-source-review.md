# V113 source review notes (cumulative V104–V112)
Base commit bc4dfc5e12501b151d7f174853a95b61de909838. The source-tree inventory contains 459 tracked files. A separate static screen was added in V112; it is not a complete manual semantic review. The V18 renderer archive was decoded and its 39 members inventoried; the original bridge, renderer, shader and public renderer header were screened for command and lifetime sites. V113 CI additionally indexes the **actual patched host and renderer** after applying all version scripts. It emits path and line numbers for CPU loops, memory, synchronization, waits, logging, GPU commands and power policies. These are review candidates, not proof of wasted work. Generated guest code and private assets are not included in the effective-source report.

## Findings and decisions
| Source / version | Finding | Action / evidence |
|---|---|---|
| src/native/input.cpp; dinput.cpp GetDeviceState | 100 key mappings; per-key full scan causes quadratic polling when keys are not pressed. Generic modifiers and DIK aliases must still match all mapped keys. | Fixed via constexpr ordered adjacency indices for SDL, DIK and VK; first-match behavior retained, no input sampling rate changes. New regression tests cover duplicate keys, unknown/out-of-range keys, all states and first-match order. |
| src/native/gamepad.cpp | SDL_NumJoysticks inside discovery loop and rescans detached slots; workload depends on connected devices. | No cache yet: hotplug correctness and workload not measured. |
| src/native/memory.cpp; V46/V96 | V46 already guards rounding/heap sizes and replaces class scan; V96 preserves first-fit through lazy index. ArenaUsage traverses used ranges under mutex, only relevant if perf statistics active. | No duplicate allocator changes. Large-free invalid pointer and reservation boundary handling need dedicated lifetime tests before editing. |
| src/native/config.cpp | Per-call environment-key construction, once flag and map lookup. | Most hot consumers already use local static settings; do not cache live environment semantics globally. |
| src/native/perf_hint.cpp; V31 | Per-frame hints use target FPS, changing target only when requested. | Retain ADPF; no artificial caps. |
| src/native/watchdog.cpp | Backtrace logging and dladdr from signal handler can be unsafe and only run on a stall; one idle wake/s. | Do not remove crash diagnostics without replacement; consider signal-safe capture separately. |
| src/native/dsound.cpp; V100/V101 | Live audio slots, PCM specialization and cached gains already exist. | Retain exact sample ordering and mixer mutex; no aggressive precision changes. |
| src/native/kernel32.cpp; V97/V98/V102 | APC wakes and critical-section lookup already optimized. | Keep event ordering and pending wake predicates; require concurrency tests before wider changes. |
| src/native/runtime.cpp; V83/V98/V104 | Two-level dispatch and exact negative lookup already integrated; expired trace flag cleared via CAS. | Do not reapply obsolete V104 import-offset patch. |
| native-v106/107 | Uniform upload paths depend on retired slot, layout, CPU shadow and host cache type. | V112 removes duplicate comparisons; preserve exact bytes and fences. |
| native-v109 | Deferred release scans pending list; V112 deque avoids shifting survivors. | Retain three-frame delay and ownership; test actual frame-time effects. |
| native-v105/108/112 | Exact shader caching, persistent append and hash outside mutex reduce CPU/cache overhead. | Does not prove fewer GPU instructions; preserve full equality and validation. |
| native-v58/59/60/89 | Early depth / alternate depth pipelines can reduce GPU fragment work but remain device-sensitive. | Keep opt-in; use same-scene comparisons and existing exact software readbacks. |
| native-v75/76/88/97 | Copy/clear/mip/geometry reuse already includes overlap, revision or budget checks. | Keep reference markers; do not increase cache budgets blindly. |
| V18 src/renderer.cpp:1669,1846,2664,2757,2951 | Individual descriptor frees in base renderer. | Inspect patched pool lifetime before any batch free; driver cost not quantified. |
| V18 src/renderer.cpp:1469–1471 | Base chooses IDENTITY when supported; compositor rotation may cost GPU work. | No forced prerotation pending actual V111 surface log. |
| native-v49 and V105 device note | sysmem-only was reported to resolve flicker/stutter on Adreno 840v2. | Keep known-good driver selection and lossless policy. Do not force GMEM, no UBWC claim. |
| android/java/.../GameActivity.java | Source asks for 60/90 Hz, but V20 packaging uses existing base APK Java and V104 log reported 120 Hz. | Do not claim current APK limited to 60; actual installed bytecode and display mode need verification. |
| src/core DBPF/VFS/RefPack | Spore-specific source files are not included in src/native/Makefile SRCS. | No claimed Mafia II runtime benefit from editing dead build paths. |
| tools/repository_audit.py | V112 static inventory did not analyze final cumulative renderer or give hotspots by line. | V113 expands file-by-file candidate list and exports early audit artifact. |

## Quantification
The source contains 100 keyboard mappings. For a full poll of 100 entries, all keys up, the old DIK loop tests 10000 mapping entries. New lists test only matching entries, approximately 100 plus duplicate DIK aliases, with one constant-time head lookup per query. Exact count is derivable from the actual mapping table; no claim about whole CPU utilization or GPU/thermal improvement. New code changes no graphics settings or GPU rendering.
V112/V113 build/test status and S26 Ultra before/after FPS, GPU busy, per-thread CPU time, memory and temperature must be recorded separately. No whole-device savings measured here.
