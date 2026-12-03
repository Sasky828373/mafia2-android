# V42 NativeChecksum

The actual V37 shipped libmain.so identifies f_006141c0 at 0x20e52e0. Disassembly shows the cdecl arguments, low/high 16-bit checksum accumulators, 65521 modulus, 5552-byte chunks and byte-by-byte acquire loads. The V37 profile attributes 13 samples to this function. V42 adds a guarded ARM64 NEON Adler-32 implementation; it uses the standard checksum for valid zlib state and falls back for unusual arguments, small buffers or potential guest-stack aliases. v42_native_adler=0 disables it. It is not a complete replacement for the outer inflate state machine.

Other changes: native exact two-byte refill, short-period LZ match copies, division-free ring wrapping, exact shader cache word-length guard, thread-safe file-watch initialization and relaxed max I/O statistics. Existing V41 shader cache and physics compare paths stay enabled; no new reductions in physics or visual quality. CI compares the actual checksum against zlib on the host and a scalar reference on AArch64 QEMU, tests incremental checksums and output bounds, and retains the Vulkan/bridge tests.

No fully native rewrite of the proprietary game or PhysX solver, no device FPS/temperature guarantee.