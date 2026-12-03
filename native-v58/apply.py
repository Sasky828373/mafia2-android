#!/usr/bin/env python3
"""V58: guarded early fragment depth testing for read-only blended draws."""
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
    edit(p,"    bool strictEarlyReadDepth = false;",
         "    bool strictEarlyReadDepth = false;\n    bool earlyBlendedReadDepth = false;")
    edit(p,"    std::uint64_t fullOverwriteTransitions = 0, opaqueEarlyDepthDraws = 0;",
         "    std::uint64_t fullOverwriteTransitions = 0, opaqueEarlyDepthDraws = 0;\n    std::uint64_t earlyBlendedDepthDraws = 0;")
    p=root/"src/renderer.cpp"
    edit(p,'''    const bool strictEarly = vk.options.strictEarlyReadDepth && !vk.queryActive &&
        !depthWrite && !state.stencilTest && !state.blend &&
        vk.renderDepthFormat != VK_FORMAT_UNDEFINED && state.depthTest &&
        state.depthCompare != VK_COMPARE_OP_ALWAYS && state.depthCompare != VK_COMPARE_OP_NEVER &&
        state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage();
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly;''',
         '''    // Translated D3D9 fragment programs have no storage side effects.
    // Keep every V39 guard: depth/stencil writes, alpha rejection,
    // shader depth/coverage changes and queries are excluded. Blending
    // occurs at color output after depth testing in either path.
    const bool strictEarlyEligible = !vk.queryActive &&
        !depthWrite && !state.stencilTest &&
        vk.renderDepthFormat != VK_FORMAT_UNDEFINED && state.depthTest &&
        state.depthCompare != VK_COMPARE_OP_ALWAYS && state.depthCompare != VK_COMPARE_OP_NEVER &&
        state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage();
    const bool strictEarly = vk.options.strictEarlyReadDepth && strictEarlyEligible && !state.blend;
    const bool earlyBlend = vk.options.strictEarlyReadDepth && vk.options.earlyBlendedReadDepth &&
        strictEarlyEligible && state.blend;
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend;''')
    edit(p,'''    vk.counters.opaqueEarlyDepthDraws += (earlyOpaque || strictEarly) && shadeFragments;''',
         '''    vk.counters.opaqueEarlyDepthDraws += (earlyOpaque || strictEarly) && shadeFragments;
    vk.counters.earlyBlendedDepthDraws += earlyBlend && shadeFragments;
    if (earlyBlend && shadeFragments && vk.graphicsTrace)
        vk.graphicsTrace.line("early_blend,%llu,%llu",
            static_cast<unsigned long long>(vk.counters.frames+1),
            static_cast<unsigned long long>(info.program));''')
    p=root/"bridge.cpp"
    edit(p,'''            o.exactBlockRect = o.exactMipRect && !gameMarker("mafia2-vulkan-v57-reference-blocks.enable");''',
         '''            o.exactBlockRect = o.exactMipRect && !gameMarker("mafia2-vulkan-v57-reference-blocks.enable");
            o.earlyBlendedReadDepth = o.strictEarlyReadDepth &&
                !gameMarker("mafia2-vulkan-v58-reference-blend.enable");''')
    edit(p,'''                o.strictEarlyReadDepth=false;''',
         '''                o.strictEarlyReadDepth=false;
                o.earlyBlendedReadDepth=false;''')
    edit(p,"Mafia2 Vulkan V57 ExactBlock","Mafia2 Vulkan V58 EarlyBlend",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"blend_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV57Blocks(layout,options.validation);",
         "    verifyV57Blocks(layout,options.validation);\n    verifyV58Blend(layout,options.validation);")
    print("V58: guarded early depth on blended read-only draws; exact pixel and query regression")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
