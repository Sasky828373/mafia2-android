#!/usr/bin/env python3
"""V59: guarded opaque depth-writing early tests and interval telemetry."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool earlyBlendedReadDepth = false;",
         "    bool earlyBlendedReadDepth = false;\n    bool earlyOpaqueWriteDepth = false;")
    edit(p,"    std::uint64_t earlyBlendedDepthDraws = 0;",
         "    std::uint64_t earlyBlendedDepthDraws = 0;\n    std::uint64_t earlyOpaqueWriteDraws = 0;")
    p=root/"src/renderer.cpp"
    edit(p,'''    const bool strictEarlyEligible = !vk.queryActive &&
        !depthWrite && !state.stencilTest &&''','''    const bool strictEarlyEligible = !vk.queryActive &&
        !state.stencilTest &&''')
    edit(p,'''    const bool strictEarly = vk.options.strictEarlyReadDepth && strictEarlyEligible && !state.blend;
    const bool earlyBlend = vk.options.strictEarlyReadDepth && vk.options.earlyBlendedReadDepth &&
        strictEarlyEligible && state.blend;
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend;''','''    const bool strictEarly = vk.options.strictEarlyReadDepth && strictEarlyEligible &&
        !depthWrite && !state.blend;
    const bool earlyBlend = vk.options.strictEarlyReadDepth && vk.options.earlyBlendedReadDepth &&
        strictEarlyEligible && !depthWrite && state.blend;
    // The D3D9 translator emits no storage writes. The pipeline has one
    // sample and no alpha-to-coverage; alpha test, discard, shader depth
    // replacement, queries and stencil are excluded by strict eligibility.
    // Preserve the actual depth comparison, writes and primitive order.
    const bool earlyWrite = vk.options.strictEarlyReadDepth && vk.options.earlyOpaqueWriteDepth &&
        strictEarlyEligible && depthWrite && !state.blend;
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend || earlyWrite;''')
    edit(p,'''    vk.counters.earlyBlendedDepthDraws += earlyBlend && shadeFragments;''','''    vk.counters.earlyBlendedDepthDraws += earlyBlend && shadeFragments;
    vk.counters.earlyOpaqueWriteDraws += earlyWrite && shadeFragments;
    if (earlyWrite && shadeFragments && vk.graphicsTrace)
        vk.graphicsTrace.line("early_opaque_write,%llu,%llu",
            static_cast<unsigned long long>(vk.counters.frames+1),
            static_cast<unsigned long long>(info.program));''')
    p=root/"bridge.cpp"
    edit(p,'''            o.earlyBlendedReadDepth = o.strictEarlyReadDepth &&
                !gameMarker("mafia2-vulkan-v58-reference-blend.enable");''','''            o.earlyBlendedReadDepth = o.strictEarlyReadDepth &&
                !gameMarker("mafia2-vulkan-v58-reference-blend.enable");
            o.earlyOpaqueWriteDepth = o.strictEarlyReadDepth &&
                !gameMarker("mafia2-vulkan-v59-reference-write-depth.enable");''')
    edit(p,'''                o.earlyBlendedReadDepth=false;''','''                o.earlyBlendedReadDepth=false;
                o.earlyOpaqueWriteDepth=false;''')
    edit(p,'''            logError("V17Work", line);''','''            logError("V17Work", line);
            std::snprintf(line, sizeof(line),
                "frame=%llu early_blend_draws=%llu early_opaque_write_draws=%llu texture_update_bytes=%llu repeated_image_copies=%llu",
                asUll(stats.frames), asUll(stats.earlyBlendedDepthDraws - prev.earlyBlendedDepthDraws),
                asUll(stats.earlyOpaqueWriteDraws - prev.earlyOpaqueWriteDraws),
                asUll(stats.textureUpdateBytes - prev.textureUpdateBytes),
                asUll(stats.repeatedImageCopiesSkipped - prev.repeatedImageCopiesSkipped));
            logError("V59GpuWork", line);''')
    edit(p,"Mafia2 Vulkan V58 EarlyBlend","Mafia2 Vulkan V59 OpaqueDepth",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"depth_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV58Blend(layout,options.validation);","    verifyV58Blend(layout,options.validation);\n    verifyV59WriteDepth(layout,options.validation);")
    print("V59: opaque depth-writing early tests, guards, exact pixels and interval GPU-work counters")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
