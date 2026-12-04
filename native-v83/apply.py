#!/usr/bin/env python3
"""V83 restore secondary native dispatch cache on compact path; sparse large geometry."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/runtime.cpp"
    s=p.read_text()
    secondary="""    const uint32_t si = ((target ^ (target >> 11)) * 2246822519u) >> 20;
    const uint64_t secondary = __atomic_load_n(&hot_secondary[si], __ATOMIC_RELAXED);
    if (__builtin_expect(uint32_t(secondary >> 32) == target && target, 0)) {
        hot[hi] = secondary;
        return reinterpret_cast<RecompFn>(base + intptr_t(int32_t(uint32_t(secondary))));
    }
"""
    compact="    if (g_compact_hash) {\n"
    if s.count(secondary)!=1 or s.count(compact)!=1:
        raise RuntimeError("V83 dispatch secondary/compact anchors differ")
    # V29 replaces the first hash walk, which is already AFTER V21's
    # secondary lookup. Move the lookup only if a source variant needs it.
    if s.index(secondary)>s.index(compact):
        s=s.replace(secondary,"").replace(compact,secondary+compact)
    old="""                if (off == intptr_t(int32_t(off)))
                    hot[hi] = (uint64_t(target) << 32) | uint32_t(int32_t(off));"""
    new="""                if (off == intptr_t(int32_t(off))) {
                    const uint64_t entry = (uint64_t(target) << 32) | uint32_t(int32_t(off));
                    __atomic_store_n(&hot_secondary[si], entry, __ATOMIC_RELAXED);
                    hot[hi] = entry;
                }"""
    # V38 can leave the V29 compact hit using the original atomic store.
    # Restrict the replacement to the compact hash block, not the fallback.
    begin=s.index(compact)
    end=s.index("                return fn;",begin)
    block=s[begin:end]
    atomic_old="""                if (off == intptr_t(int32_t(off)))
                    __atomic_store_n(&hot[hi], (uint64_t(target) << 32) | uint32_t(int32_t(off)), __ATOMIC_RELAXED);"""
    # V36 already populates both caches; V38 changes the primary store to TLS.
    # Preserve the already-correct compact hit rather than reapplying V83.
    already="""                if (off == intptr_t(int32_t(off))) {
                    const uint64_t cached = (uint64_t(target) << 32) | uint32_t(int32_t(off));
                    __atomic_store_n(&hot_secondary[si], cached, __ATOMIC_RELAXED);
                    hot[hi] = cached;
                }"""
    if block.count(already)==1 or block.count(new)==1:
        pass
    elif block.count(old)==1:
        block=block.replace(old,new)
    elif block.count(atomic_old)==1:
        block=block.replace(atomic_old,new)
    else:
        raise RuntimeError("V83 compact cache fill anchor: "+repr(block))
    p.write_text(s[:begin]+block+s[end:])
    print("V83 host: restore exact second-level dispatch before compact hash walk")
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool sparseInteriorGeometry = false;",
           "    bool sparseInteriorGeometry = false;\n    bool largeSparseGeometry = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"geometry.hpp",p.parent/"v83_geometry.hpp")
    edit(p,'#include "v38_work.hpp"','#include "v38_work.hpp"\n#include "v83_geometry.hpp"')
    edit(p,'''                if (vk.options.sparseInteriorGeometry &&
                    work::likelySparseGeometry(old, incoming, first, end)) {
                    std::size_t changed = 0;
                    work::changedGeometryBlocks(old, incoming, first, end,
                        [&](std::size_t a, std::size_t b) {
                            trimmed.add(a, b);
                            changed += b - a;
                        });''','''                const bool largeSparse = vk.options.largeSparseGeometry &&
                    work::largeSparseCandidate(old, incoming, first, end);
                if (vk.options.sparseInteriorGeometry &&
                    (largeSparse || work::likelySparseGeometry(old, incoming, first, end))) {
                    std::size_t changed = 0;
                    const auto emit = [&](std::size_t a, std::size_t b) {
                        trimmed.add(a, b);
                        changed += b - a;
                    };
                    if (work::coarseSparseScan(end-first,largeSparse)) {
                        work::hierarchicalGeometry(old, incoming, first, end,
                            [](const auto* a,const auto* b,std::size_t x,std::size_t y,auto fn) {
                                work::changedGeometryBlocks(a,b,x,y,fn);
                            },emit);
                    } else work::changedGeometryBlocks(old, incoming, first, end,emit);''')
    p=root/"bridge.cpp"
    edit(p,'''            o.sparseInteriorGeometry = !gameMarker("mafia2-vulkan-v38-reference-geometry.enable");''','''            o.sparseInteriorGeometry = !gameMarker("mafia2-vulkan-v38-reference-geometry.enable");
            // Opt-in until the large-buffer upload regression is run on device.
            o.largeSparseGeometry = o.sparseInteriorGeometry &&
                gameMarker("mafia2-vulkan-v83-large-geometry.enable");''')
    edit(p,"Mafia2 Vulkan V82 EdgeProbe","Mafia2 Vulkan V83 NativeWork",2)
    print("V83 renderer: opt-in 1-16 MiB sparse geometry; exact 16 KiB block rejection")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
