#!/usr/bin/env python3
"""V135: exact copy region containment and reverse equality proofs."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V135 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    for proof in ("++target.contentRevisions[pass.outputs[i].layer];",
                  "++dst->contentRevisions[toLayer];",
                  "if (history[i].source && !overlaps(history[i].to,to))",
                  "src.format == targetFormat && from.extent.width == to.extent.width",
                  "std::array<std::array<ImageCopySnapshot, 4>, 6> lastCopies{};"):
        if proof not in s:raise RuntimeError("V135 copy history proof missing: "+proof)
    # No extra persistent records, no physical aliasing, no changes
    # to allocation, image layout, descriptor lifetime or copy ordering.
    a=s.index("void Renderer::blit(Texture source")
    b=s.index("bool Renderer::repeatedFullCopy(",a)
    block=s[a:b]
    # V65 already implements containment, and V81 promotes valid hits.
    # Preserve both instead of patching the obsolete V54 expression.
    for proof in ("const bool contained = vk.options.exactContainedCopies && copy &&",
                  "last.filter != effectiveFilter",
                  "work::promoteCopyRecord(copyHistory,copyIndex)"):
        if proof not in block: raise RuntimeError("V135 missing V65/V81 contract: "+proof)
    block=edit(block,'''    const auto transfer = copy ? VK_PIPELINE_STAGE_2_COPY_BIT : VK_PIPELINE_STAGE_2_BLIT_BIT;''',
        '''    // A previous destination->source exact copy is also a proof of
    // equality, provided the old source revision is still current and
    // the recorded destination region has not been overwritten.
    if (dst && copy && vk.options.exactContainedCopies && vk.options.multiRegionCopyCache &&
        !vk.options.graphicsReference && src.defined && dst->defined) {
        for (const auto& last : src.lastCopies[fromLayer]) {
            if (last.source == destination && last.sourceLayer == toLayer &&
                last.sourceRevision == dst->contentRevisions[toLayer] &&
                last.filter == VK_FILTER_NEAREST &&
                m2v135::covered(last.to,last.from,from,to)) {
                ++vk.counters.repeatedImageCopiesSkipped;
                return;
            }
        }
    }
    const auto transfer = copy ? VK_PIPELINE_STAGE_2_COPY_BIT : VK_PIPELINE_STAGE_2_BLIT_BIT;''')
    s=s[:a]+block+s[b:]
    # Do not extend the bridge's pre-pass proof until its active-attachment
    # and layout lifetime checks have dedicated reverse-copy tests.
    shutil.copyfile(HERE/"copy_proof.hpp",p.parent/"v135_copy_proof.hpp")
    p.write_text('#include "v135_copy_proof.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V134 CrossPort","Mafia2 Vulkan V135 CopyProof",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV75Regions(bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV75Regions(bool validation) {")
    s=edit(s,"    verifyV75Regions(options.validation);",
           "    verifyV75Regions(options.validation);\n    verifyV135CopyProof(options.validation);")
    p.write_text(s)
    print("V135: preserve V65/V81 containment, add guarded reverse copy equality")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
