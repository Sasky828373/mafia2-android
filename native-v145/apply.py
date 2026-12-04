#!/usr/bin/env python3
"""V145: BO2-inspired read-only alpha-test early fragment rejection."""
import argparse
from pathlib import Path
import shutil
import re
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V145 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"include/m2vk.hpp"
    s=p.read_text()
    s=edit(s,"    bool earlyOpaqueWriteDepth = false;",
             "    bool earlyOpaqueWriteDepth = false;\n    bool earlyReadAlphaV145 = false;")
    p.write_text(s)
    p=root/"src/renderer.cpp"
    s=p.read_text()
    # Only widen the shader-discard case if the actual stage metadata
    # proves the combined flag contains precisely discard and depth output.
    shader_headers=list((root/"src").rglob("*.hpp"))+list((root/"include").rglob("*.hpp"))
    discard_proven=any(re.search(r"affectsDepthOrCoverage\s*\([^)]*\)\s*(?:const\s*)?\{\s*return\s+(?:discardsFragments\s*\|\|\s*writesDepth|writesDepth\s*\|\|\s*discardsFragments)\s*;\s*\}",h.read_text()) for h in shader_headers)
    shader_coverage="false" if discard_proven else "pixel.affectsDepthOrCoverage()"
    a=s.index("void Renderer::draw(const Draw& info)")
    b=s.index("void Renderer::clear(",a)
    block=s[a:b]
    for proof in ("!vk.queryActive", "!state.stencilTest", "state.depthTest",
                  "pixel.affectsDepthOrCoverage()", "state.depthCompare != VK_COMPARE_OP_ALWAYS",
                  "const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend || earlyWrite;"):
        if proof not in block:raise RuntimeError("V145 missing draw proof: "+proof)
    block=edit(block,"    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend || earlyWrite;",
        """    const bool earlyAlphaV145 = vk.options.earlyReadAlphaV145 &&
        m2v145::early({true,vk.options.graphicsReference,
            vk.renderDepthFormat != VK_FORMAT_UNDEFINED,state.depthTest,depthWrite,
            state.stencilTest,stencilWrite,vk.queryActive,
            state.depthCompare != VK_COMPARE_OP_ALWAYS && state.depthCompare != VK_COMPARE_OP_NEVER,
            state.alphaCompare != VK_COMPARE_OP_ALWAYS,pixel.discardsFragments,
            pixel.writesDepth,"""+shader_coverage+"""});
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly || earlyBlend || earlyWrite || earlyAlphaV145;""")
    # Keep counters used by previous tests untouched; new test checks
    # the actual early variant selection via the separate stat.
    block=edit(block,"    vk.counters.earlyOpaqueWriteDraws += earlyWrite && shadeFragments;",
         "    vk.counters.earlyOpaqueWriteDraws += earlyWrite && shadeFragments;\n    vk.counters.earlyReadAlphaDrawsV145 += earlyAlphaV145 && shadeFragments;")
    s=s[:a]+block+s[b:]
    p.write_text('#include "v145_policy.hpp"\n'+s)
    p=root/"include/m2vk.hpp"
    s=p.read_text()
    s=edit(s,"    std::uint64_t earlyOpaqueWriteDraws = 0;",
        "    std::uint64_t earlyOpaqueWriteDraws = 0;\n    std::uint64_t earlyReadAlphaDrawsV145 = 0;")
    p.write_text(s)
    p=root/"bridge.cpp"
    s=p.read_text()
    s=edit(s,"            o.flushOcclusionQueries=v94Submit.queryFlush;",
        """            o.flushOcclusionQueries=v94Submit.queryFlush;
            // Independent, opt-in until Turnip device image A/B is available.
            o.earlyReadAlphaV145 = !gameMarker("mafia2-gfx-reference.enable") &&
                !gameMarker("mafia2-v144-baseline.enable") &&
                gameMarker("mafia2-v145-early-alpha.enable");""")
    p.write_text(edit(s,"Mafia2 Vulkan V144 HighImpact","Mafia2 Vulkan V145 DrawWork",2))
    shutil.copyfile(HERE/"policy.hpp",root/"src/v145_policy.hpp")
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV58Blend(const m2vk::VertexLayout& layout,bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV58Blend(const m2vk::VertexLayout& layout,bool validation) {")
    s=edit(s,"    verifyV58Blend(layout,options.validation);",
           "    verifyV58Blend(layout,options.validation);\n    verifyV145Alpha(layout,options.validation);")
    p.write_text(s)
    print("V145 read-only alpha early rejection; shader discard metadata proven:",discard_proven)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
