#!/usr/bin/env python3
"""V70 protect actively updated mip shadows from cold initial uploads."""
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
    edit(p,"    bool exactMipRows = false;","    bool exactMipRows = false;\n    bool protectActiveMipShadows = false;")
    edit(p,"    std::uint64_t partialMipBytesSaved = 0;",
         "    std::uint64_t partialMipBytesSaved = 0;\n    std::uint64_t mipShadowHits = 0, mipShadowMisses = 0, mipInitialSnapshotsSkipped = 0, mipInitialBytesSkipped = 0;")
    p=root/"src/renderer.cpp"
    edit(p,'''    if(vk.options.exactMipRows && ((block.width==1 && block.bytes==4) ||
        (vk.options.exactMipRect && vk.options.exactBlockRect && block.width==4 &&
         (block.bytes==8 || block.bytes==16))))
        vk.mipShadow.remember(id,pixels.data,pixels.size);''','''    if(vk.options.exactMipRows && ((block.width==1 && block.bytes==4) ||
        (vk.options.exactMipRect && vk.options.exactBlockRect && block.width==4 &&
         (block.bytes==8 || block.bytes==16))) && work::MipShadow::eligible(pixels.size)) {
        if(vk.options.protectActiveMipShadows) {
            if(!vk.mipShadow.rememberInitial(id,pixels.data,pixels.size)) {
                ++vk.counters.mipInitialSnapshotsSkipped;
                vk.counters.mipInitialBytesSkipped+=pixels.size;
            }
        } else vk.mipShadow.remember(id,pixels.data,pixels.size);
    }''')
    edit(p,'''    auto* shadow = vk.options.exactMipRows && ((block.width==1 && block.bytes==4) || exactBlocks) ?
        vk.mipShadow.find(id,pixels.size) : nullptr;''','''    const bool shadowEligible=vk.options.exactMipRows && ((block.width==1 && block.bytes==4) || exactBlocks) &&
        work::MipShadow::eligible(pixels.size);
    auto* shadow=shadowEligible ? vk.mipShadow.find(id,pixels.size) : nullptr;
    if(shadowEligible) {
        if(shadow)++vk.counters.mipShadowHits;
        else ++vk.counters.mipShadowMisses;
    }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.exactMipRows = !gameMarker("mafia2-vulkan-v55-reference-mips.enable");''','''            o.exactMipRows = !gameMarker("mafia2-vulkan-v55-reference-mips.enable");
            o.protectActiveMipShadows = o.exactMipRows &&
                !gameMarker("mafia2-vulkan-v70-reference-admission.enable");''')
    edit(p,'''                o.exactMipRows=false;''','''                o.exactMipRows=false;
                o.protectActiveMipShadows=false;''')
    edit(p,'''            logError("V60GpuWork", line);''','''            logError("V60GpuWork", line);
            std::snprintf(line, sizeof(line),
                "frame=%llu mip_shadow_hits=%llu mip_shadow_misses=%llu initial_snapshots_skipped=%llu initial_snapshot_bytes_skipped=%llu",
                asUll(stats.frames),asUll(stats.mipShadowHits-prev.mipShadowHits),
                asUll(stats.mipShadowMisses-prev.mipShadowMisses),
                asUll(stats.mipInitialSnapshotsSkipped-prev.mipInitialSnapshotsSkipped),
                asUll(stats.mipInitialBytesSkipped-prev.mipInitialBytesSkipped));
            logError("V70MipWork", line);''')
    edit(p,"Mafia2 Vulkan V69 ResidentMips","Mafia2 Vulkan V70 ActiveMips",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV69ResidentMips(options.validation);","    verifyV69ResidentMips(options.validation);\n    verifyV70ActiveMips(options.validation);")
    print("V70: active shadow admission and exact interval hit/miss counters")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
