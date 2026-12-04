#!/usr/bin/env python3
"""V140: extend the existing pre-pass copy proof without changing pass ordering."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError(f"V140 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    a=s.index("bool Renderer::repeatedFullCopy(")
    b=s.index("void Renderer::blitToWindow(",a)
    block=s[a:b]
    for proof in ("last.source == source && last.sourceLayer == 0",
                  "last.sourceRevision == src.contentRevisions[0]",
                  "sameRect(last.from, {{0, 0}, src.extent})",
                  "sameRect(last.to, {{0, 0}, dst.extent})"):
        if proof not in block: raise RuntimeError("V140 missing pre-pass proof: "+proof)
    # This is deliberately placed after the existing resource/format/state
    # guards and exact single-record test, never before them.
    block=edit(block,"""    return false;
}
""","""    if (source != destination && !vk.options.graphicsReference &&
        vk.options.multiRegionCopyCache && vk.options.exactContainedCopies &&
        src.extent.width == dst.extent.width && src.extent.height == dst.extent.height &&
        src.format == dst.format && src.defined && dst.defined) {
        const VkRect2D from{{0,0},src.extent}, to{{0,0},dst.extent};
        const auto& history=dst.lastCopies[0];
        if (vk.options.extendedRegionCopyCache && history[1].source &&
            m2v136::covered(from,to,history,[&](const auto& last) {
                return last.source == source && last.sourceLayer == 0 &&
                    last.sourceRevision == src.contentRevisions[0] &&
                    last.filter == VK_FILTER_NEAREST;
            })) return true;
        // A prior full copy in the opposite direction also proves
        // equality if the opposite source revision is still current.
        for (const auto& last : src.lastCopies[0])
            if (last.source == destination && last.sourceLayer == 0 &&
                last.sourceRevision == dst.contentRevisions[0] &&
                last.filter == VK_FILTER_NEAREST &&
                sameRect(last.from,to) && sameRect(last.to,from)) return true;
    }
    return false;
}
""")
    s=s[:a]+block+s[b:]
    p.write_text(s)
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in ("safeRepeatedCopy && pass && !clears && !coverage",
                  "!std::any_of(passTargets.begin(), passTargets.end(), touchesCopy) && !touchesCopy(passDepth)",
                  "renderer->repeatedFullCopy(from.handle, to.handle)"):
        if proof not in s: raise RuntimeError("V140 active attachment guard missing: "+proof)
    p.write_text(edit(s,"Mafia2 Vulkan V139 PCMBlock","Mafia2 Vulkan V140 PassProof",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV75Regions(bool validation) {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyV75Regions(bool validation) {")
    s=edit(s,"    verifyV136Union(options.validation);","    verifyV136Union(options.validation);\n    verifyV140PassProof(options.validation);")
    p.write_text(s)
    print("V140: extend guarded pre-pass full copy proof to exact region unions and reverse full copies")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
