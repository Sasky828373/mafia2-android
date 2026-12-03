# V51 NativeCopies

Targets NativeMemmove and ShadowCopy-related CPU work, which appeared in the prior V37 profile. The 18 guest CRT memmove/memcpy entry points retain their native guest ABI, argument order, exact overlap semantics and optional statistics. Ten common fixed sizes from 1 to 64 bytes use compile-time-sized copies through a temporary snapshot, allowing the compiler to generate register loads/stores; other sizes retain libc memmove. Zero and same-address moves avoid the copy. This does not claim that all native copies are faster than optimized Bionic.

D3D9 shadow lock/unlock metadata gets a bounded 64-entry exact pointer/subresource cache under the existing g_mutex. The map remains the owner. Every matching entry is invalidated before resource erasure; misses use the original map. No removal of g_copy_rw, no changed GPU synchronization or resource contents, no new rendering-policy changes. All V49 diagnostics and V50 changes remain.

Local C++17 -O2 -Wall -Wextra -Werror -fsanitize=undefined test passed 297216 overlap/guard-buffer copy cases and 200000 randomized cache/lifetime operations. CI repeats these checks on host and ARM64 QEMU. No phone-side CPU/GPU, FPS, artifact or heat measurements yet.
V53 build correction: V51 failed at its old pre-V35 memmove patch anchor. Apply to V35's existing non-overlap/overlap split; retain the memcpy optimization for larger non-overlapping ranges. The corrected engine integration still requires CI.
