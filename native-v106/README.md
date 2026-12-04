# V106 BandwidthShader

V104 device measurement with sysmem and lower graphics: 454–1078 KiB uniform writes/frame, 25.91 ms maximum pipeline compilation and 98–114 FPS. Preserve V105 full-quality settings and Adreno840v2 sysmem-only default. Do not disable UBWC or reduce rendering quality.

For an existing completed persistent uniform slot with the same layout, CPU-cached memory, no separate shadow and 256–4096 bytes, compare packed values exactly and write only dirty 16-byte register ranges. The existing shadow path remains unchanged, and the graphics reference marker keeps the original host-cached full writes. No change to buffer allocation, synchronization, draw data or layout. The initial comparison may cost more than a full write on dense streaming data; actual usage and speedup require measurements. Unit tests cover sparse, dense, equal and unaligned data.

V19 already registers the pinned SPIRV-Tools performance recipe and preserves interfaces/bindings/spec constants. V93 erroneously repeated the same recipe; V106 removes that duplicate and redundant validation before the existing candidate acceptance/validation path. The V93 opt-in still allows bounded size growth (up to 25%); a fresh separate disk cache prevents reusing old double-recipe results. No default shader-policy change. V22 shared module admission grows from 4 to 8 MiB of original bytecode and 2048 to 4096 handles, avoiding recompilation only if the existing bound was hit. Exact byte equality and original release rules remain. Extra RAM/driver handles may be retained. No actual device performance improvement claimed. V94 submit modes remain separately testable.

CI integration and device A/B pending.
