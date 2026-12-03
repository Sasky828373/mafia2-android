#!/usr/bin/env python3
"""V94: independently tunable submit threshold and exact large spare transfers."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v94_work.hpp")
    edit(p,'#include "v83_geometry.hpp"','#include "v83_geometry.hpp"\n#include "v94_work.hpp"')
    edit(p,'''            if (sparePage.hostCached && spare.edits.bytes() <= 1024 * 1024) {
                const auto* old = static_cast<const std::uint8_t*>(sparePage.mapped) + spare.slice.offset;
                for (const auto& range : spare.edits) {
                    if (!std::memcmp(old + range.first, incoming + range.first, range.end - range.first))
                        continue;
                    work::changedGeometryBlocks(old, incoming, range.first, range.end,
                        [&](std::size_t a, std::size_t b) { exactSpare.add(a, b); });
                }
                required = &exactSpare;
            }''','''            if (m2v94::scanSpare(sparePage.hostCached,
                    vk.options.largeSparseGeometry && !vk.options.graphicsReference,spare.edits.bytes())) {
                const auto* old = static_cast<const std::uint8_t*>(sparePage.mapped) + spare.slice.offset;
                for (const auto& range : spare.edits) {
                    m2v94::spareRange(old,incoming,range.first,range.end,
                        [](const auto* a,const auto* b,std::size_t x,std::size_t y,auto emit) {
                            work::changedGeometryBlocks(a,b,x,y,emit);
                        },[&](std::size_t a,std::size_t b){exactSpare.add(a,b);});
                }
                required = &exactSpare;
            }''')
    p=root/"bridge.cpp"
    edit(p,'#include "src/v86_work.hpp"','#include "src/v86_work.hpp"\n#include "src/v94_work.hpp"')
    edit(p,'''            if (!gameMarker("mafia2-vulkan-single-submit.enable")) {
                o.earlySubmitAfterDraws = 256;
                o.flushOcclusionQueries = true;
            }''','''            const auto v94Submit=m2v94::policy(
                gameMarker("mafia2-vulkan-single-submit.enable"),
                gameMarker("mafia2-gfx-reference.enable"),
                gameMarker("mafia2-vulkan-v94-demand-submit.enable"),
                gameMarker("mafia2-vulkan-v94-batch1024.enable"),
                gameMarker("mafia2-vulkan-v94-batch512.enable"));
            o.earlySubmitAfterDraws=v94Submit.draws;
            o.flushOcclusionQueries=v94Submit.queryFlush;''')
    edit(p,"Mafia2 Vulkan V93 ShaderPerformance","Mafia2 Vulkan V94 QueueMemory",2)
    print("V94: independent submit policy; exact cached spare geometry up to 16 MiB with V83 opt-in")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
