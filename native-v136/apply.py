#!/usr/bin/env python3
"""V136: exact union coverage for disjoint image copies."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError(f"V136 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    for proof in ("const bool contained = vk.options.exactContainedCopies && copy &&",
                  "if (history[i].source && !overlaps(history[i].to,to))",
                  "++dst->contentRevisions[toLayer];",
                  "src.format == targetFormat && from.extent.width == to.extent.width"):
        if proof not in s: raise RuntimeError("V136 missing proof: "+proof)
    a=s.index("void Renderer::blit(Texture source")
    b=s.index("bool Renderer::repeatedFullCopy(",a)
    block=s[a:b]
    marker="    // A previous destination->source exact copy is also a proof of"
    block=edit(block,marker,'''    // Existing single-record fast paths have already had their chance.
    // Reuse only disjoint exact-copy history with the same source revision.
    if (dst && copy && src.defined && dst->defined &&
        !vk.options.graphicsReference && vk.options.multiRegionCopyCache &&
        vk.options.exactContainedCopies && vk.options.extendedRegionCopyCache) {
        const auto& history = dst->lastCopies[toLayer];
        if (history[1].source && m2v136::covered(from,to,history,[&](const auto& last) {
            return last.source == source && last.sourceLayer == fromLayer &&
                last.sourceRevision == src.contentRevisions[fromLayer] &&
                last.filter == effectiveFilter;
        })) {
            ++vk.counters.repeatedImageCopiesSkipped;
            return;
        }
    }
'''+marker)
    s=s[:a]+block+s[b:]
    shutil.copyfile(HERE/"coverage.hpp",p.parent/"v136_coverage.hpp")
    p.write_text('#include "v136_coverage.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V135 CopyProof","Mafia2 Vulkan V136 RegionUnion",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV75Regions(bool validation) {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyV75Regions(bool validation) {")
    s=edit(s,"    verifyV135CopyProof(options.validation);","    verifyV135CopyProof(options.validation);\n    verifyV136Union(options.validation);")
    p.write_text(s)
    print("V136: disjoint exact-copy union coverage, original transfer fallback retained")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
