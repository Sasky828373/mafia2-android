#!/usr/bin/env python3
"""V54: conservative Vulkan load-op negotiation and exact region copy history."""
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
    edit(p,"    bool perAspectClears = true;",
         "    bool perAspectClears = true;\n    bool multiRegionCopyCache = true;")
    p=root/"src/renderer.cpp"
    # Instance requests 1.3. LOAD_OP_NONE is NOT a core 1.3 load op.
    # Prefer the EXT extension recognized by the older host validation
    # stack. For KHR-only drivers retain LOAD until validated separately.
    # STORE_OP_NONE is independently core in 1.3 and is not changed.
    edit(p,'''    if (options.omitUnusedColorLoads) {
        if (supports("VK_KHR_load_store_op_none", 1))
            loadStoreNone = "VK_KHR_load_store_op_none";
        else if (supports("VK_EXT_load_store_op_none", 1))
            loadStoreNone = "VK_EXT_load_store_op_none";
    }''','''    if (options.omitUnusedColorLoads && supports("VK_EXT_load_store_op_none", 1))
        loadStoreNone = "VK_EXT_load_store_op_none";''')
    edit(p,'''    std::array<ImageCopySnapshot, 6> lastCopies{};''',
         '''    // Two exact nonoverlapping regions per face; no pixel hashes.
    // Existing whole-face invalidation resets both records.
    std::array<std::array<ImageCopySnapshot, 2>, 6> lastCopies{};''')
    edit(p,'''        const auto& last = dst->lastCopies[toLayer];
        if (last.source == source && last.sourceLayer == fromLayer &&
            last.sourceRevision == src.contentRevisions[fromLayer] &&
            last.filter == effectiveFilter && sameRect(last.from, from) && sameRect(last.to, to)) {
            ++vk.counters.repeatedImageCopiesSkipped;
            return;
        }''','''        for (const auto& last : dst->lastCopies[toLayer]) {
            if (last.source == source && last.sourceLayer == fromLayer &&
                last.sourceRevision == src.contentRevisions[fromLayer] &&
                last.filter == effectiveFilter && sameRect(last.from, from) && sameRect(last.to, to)) {
                ++vk.counters.repeatedImageCopiesSkipped;
                return;
            }
        }''')
    edit(p,'''        dst->lastCopies[toLayer] = {source, src.contentRevisions[fromLayer], from, to, effectiveFilter, fromLayer};''',
         '''        auto& history = dst->lastCopies[toLayer];
        if (!vk.options.multiRegionCopyCache) history = {};
        else {
            // Rectangles were normalized/validated above. Use 64-bit
            // endpoints; touching edges are disjoint. Any overlap makes
            // the entire old record unusable, even for one changed pixel.
            const auto overlaps = [](const VkRect2D& a, const VkRect2D& b) {
                return std::int64_t(a.offset.x) < std::int64_t(b.offset.x)+b.extent.width &&
                       std::int64_t(b.offset.x) < std::int64_t(a.offset.x)+a.extent.width &&
                       std::int64_t(a.offset.y) < std::int64_t(b.offset.y)+b.extent.height &&
                       std::int64_t(b.offset.y) < std::int64_t(a.offset.y)+a.extent.height;
            };
            for (auto& old : history)
                if (old.source && overlaps(old.to,to)) old = {};
            if (history[0].source) history[1] = history[0];
        }
        history[0] = {source, src.contentRevisions[fromLayer], from, to, effectiveFilter, fromLayer};''')
    edit(p,'''    const auto& last = dst.lastCopies[0];
    return last.source == source && last.sourceLayer == 0 &&
        last.sourceRevision == src.contentRevisions[0] && last.filter == VK_FILTER_NEAREST &&
        sameRect(last.from, {{0, 0}, src.extent}) && sameRect(last.to, {{0, 0}, dst.extent});''',
         '''    for (const auto& last : dst.lastCopies[0])
        if (last.source == source && last.sourceLayer == 0 &&
            last.sourceRevision == src.contentRevisions[0] && last.filter == VK_FILTER_NEAREST &&
            sameRect(last.from, {{0, 0}, src.extent}) && sameRect(last.to, {{0, 0}, dst.extent}))
            return true;
    return false;''')
    p=root/"bridge.cpp"
    edit(p,'''            o.perAspectClears = !gameMarker("mafia2-vulkan-v53-reference-aspects.enable");''',
         '''            o.perAspectClears = !gameMarker("mafia2-vulkan-v53-reference-aspects.enable");
            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");''')
    edit(p,'''                o.exactRepeatedClears=false;''','''                o.exactRepeatedClears=false;
                o.multiRegionCopyCache=false;''')
    edit(p,"Mafia2 Vulkan V53 ExactGPU","Mafia2 Vulkan V54 ExactTransfers",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",
         (HERE/"copy_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV53Aspects(layout, options.validation);",
         "    verifyV53Aspects(layout, options.validation);\n    verifyV54Regions(options.validation);")
    print("V54: EXT load-op negotiation, exact two-region render-target copy cache")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
