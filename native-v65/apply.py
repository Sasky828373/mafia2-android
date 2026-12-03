#!/usr/bin/env python3
"""V65: skip exact unscaled subcopies already covered by a valid copy record."""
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
    edit(p,"    bool multiRegionCopyCache = true;",
           "    bool multiRegionCopyCache = true;\n    bool exactContainedCopies = false;")
    p=root/"src/renderer.cpp"
    edit(p,'''            if (last.source == source && last.sourceLayer == fromLayer &&
                last.sourceRevision == src.contentRevisions[fromLayer] &&
                last.filter == effectiveFilter && sameRect(last.from, from) && sameRect(last.to, to)) {
                ++vk.counters.repeatedImageCopiesSkipped;
                return;
            }''','''            if (last.source != source || last.sourceLayer != fromLayer ||
                last.sourceRevision != src.contentRevisions[fromLayer] ||
                last.filter != effectiveFilter)
                continue;
            const bool exact = sameRect(last.from,from) && sameRect(last.to,to);
            // Both the previous and current copies must be unscaled,
            // same-format copies with the exact same source-to-target
            // translation. Never apply containment to filtered blits.
            const bool contained = vk.options.exactContainedCopies && copy &&
                last.from.extent.width == last.to.extent.width &&
                last.from.extent.height == last.to.extent.height &&
                std::int64_t(last.to.offset.x)-last.from.offset.x ==
                    std::int64_t(to.offset.x)-from.offset.x &&
                std::int64_t(last.to.offset.y)-last.from.offset.y ==
                    std::int64_t(to.offset.y)-from.offset.y &&
                work::contains(last.from.offset.x,last.from.offset.y,
                    last.from.extent.width,last.from.extent.height,
                    from.offset.x,from.offset.y,from.extent.width,from.extent.height) &&
                work::contains(last.to.offset.x,last.to.offset.y,
                    last.to.extent.width,last.to.extent.height,
                    to.offset.x,to.offset.y,to.extent.width,to.extent.height);
            if (exact || contained) {
                ++vk.counters.repeatedImageCopiesSkipped;
                return;
            }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");''','''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");
            o.exactContainedCopies = o.multiRegionCopyCache &&
                !gameMarker("mafia2-vulkan-v65-reference-subcopy.enable");''')
    edit(p,'''                o.multiRegionCopyCache=false;''','''                o.multiRegionCopyCache=false;
                o.exactContainedCopies=false;''')
    edit(p,"Mafia2 Vulkan V64 CubeShadow","Mafia2 Vulkan V65 ExactSubcopy",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"subcopy_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV64CubeShadow(options.validation);","    verifyV64CubeShadow(options.validation);\n    verifyV65Subcopy(options.validation);")
    print("V65: exact contained unscaled render-target copies, original invalidation and barriers")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
