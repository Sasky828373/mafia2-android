#!/usr/bin/env python3
"""V89: measured GPU workload targets, isolated depth modes and small geometry reuse."""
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
    p=root/"include/m2vk.hpp"
    edit(p,"    bool largeMipShadows = false;",
           "    bool largeMipShadows = false;\n    bool smallGeometryShadows = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"shadow_budget.hpp",p.parent/"v89_shadow_budget.hpp")
    edit(p,'#include "v83_geometry.hpp"','#include "v83_geometry.hpp"\n#include "v89_shadow_budget.hpp"')
    edit(p,"    std::size_t geometryShadowBytes = 0;",
           "    std::size_t geometryShadowBytes = 0, smallGeometryShadowBytes = 0;")
    edit(p,"    geometryShadowBytes -= versions.cpuShadow.size();",
           """    if (versions.cpuShadow.size() < 4096)
        smallGeometryShadowBytes -= versions.cpuShadow.size();
    geometryShadowBytes -= versions.cpuShadow.size();""")
    edit(p,'''    constexpr std::size_t ShadowBudget = 32 * 1024 * 1024;
    if (!vk.geometryPages[slice->page].buffer.hostCached &&
        data.size >= 4096 && data.size <= 1024 * 1024 &&
        data.size <= ShadowBudget - vk.geometryShadowBytes) {''',
         '''    if (!vk.geometryPages[slice->page].buffer.hostCached &&
        m2v89::eligible(data.size,vk.geometryShadowBytes,vk.smallGeometryShadowBytes,
                        vk.options.smallGeometryShadows)) {''')
    edit(p,"            vk.geometryShadowBytes += shadow.size();",
           """            vk.geometryShadowBytes += shadow.size();
            if (shadow.size() < 4096) vk.smallGeometryShadowBytes += shadow.size();""")
    p=root/"bridge.cpp"
    edit(p,"                o.specializeDepthVertexShaders = false;",
           '''                // Independent experiment: no legacy fast-mode bundle.
                o.specializeDepthVertexShaders =
                    gameMarker("mafia2-vulkan-v89-depth-vertex.enable");''')
    edit(p,"                useReadOnlyDepth = false;",
           '''                useReadOnlyDepth =
                    gameMarker("mafia2-vulkan-v89-readonly-depth.enable") &&
                    !gameMarker("mafia2-vulkan-writable-depth.enable");''')
    edit(p,'''            o.largeMipShadows = o.exactMipRows &&
                gameMarker("mafia2-vulkan-v88-large-mips.enable");''',
         '''            o.largeMipShadows = o.exactMipRows &&
                gameMarker("mafia2-vulkan-v88-large-mips.enable");
            o.smallGeometryShadows =
                !gameMarker("mafia2-vulkan-v89-reference-small-geometry.enable");''')
    edit(p,"                o.largeMipShadows=false;","                o.largeMipShadows=false;\n                o.smallGeometryShadows=false;")
    edit(p,"                o.omitUnusedFragmentShaders=false;",
           "                o.omitUnusedFragmentShaders=false;\n                o.specializeDepthVertexShaders=false;")
    edit(p,"Mafia2 Vulkan V88 LargeMips","Mafia2 Vulkan V89 DepthBandwidth",2)
    print("V89: exact small geometry reuse within original total budget; independently gated depth experiments")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
