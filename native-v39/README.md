# V39 NativeStream

V38 is the successful base. V37 profiling matched to the actual build symbol table attributes 417 of 3962 samples to f_00616960 (guest inflate_fast). This sample includes startup/video/streaming and is not a steady-state CPU percentage guarantee.

- Enable the V35 byte-exact native DEFLATE implementation by default. Keep all existing bounds, aliasing, table, history and guest fallback checks. Tighten full stream/state field bounds. The checksum and outer decompression remain the guest's own implementation.
- Existing V35 isolated comparison covered 216 fixed/dynamic cases and 72 dictionary/window fallbacks, documented in docs/V36-validation.md. Add 512 new independent zlib fixed-stream/output-limit checks to CI, in addition to the prior tests. The new tests exercise the decoder, not the complete Android ABI or every game asset.
- Reference switch: mafia2-v39-reference-inflate.enable or v39_native_inflate=0, restart required. Native streaming reports the selected path once at first use.
- Eliminate the data race on the opt-in memmove statistics flag.
- Normal opt-in CPU profiling defaults to 4 ms instead of 1 ms; full capture remains 1 ms. cpu_profile_interval_ms can override. Normal non-profiled play is unchanged.
- Add a narrowly gated early depth option for read-only, opaque, non-query draws with no stencil, blend, alpha test, discard or fragment depth output. It is OFF by default until the device comparison, activated with mafia2-vulkan-v39-early-read-depth.enable. No old aggressive V24 switches are restored.
- Keep V38 geometry and masked-fragment improvements, driver policy, thermal management, graphics settings, resolution, PhysX and FPS cap unchanged.

Performance and visual correctness on the Galaxy S26 Ultra still require same-route device A/B. No claim that all graphics artifacts are fixed.
