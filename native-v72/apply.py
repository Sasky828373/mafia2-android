#!/usr/bin/env python3
"""V72 recover only known uploaded subresources after cache misses."""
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
    edit(p,"    bool protectActiveMipShadows = false;","    bool protectActiveMipShadows = false;\n    bool recoverPartialMipShadows = false;")
    edit(p,"    std::uint64_t partialMipBytesSaved = 0;","    std::uint64_t partialMipBytesSaved = 0;\n    std::uint64_t mipPartialRecoveries = 0, mipUnknownUploads = 0;")
    p=root/"src/renderer.cpp"
    edit(p,'''    auto* shadow=shadowEligible ? vk.mipShadow.find(id,pixels.size) : nullptr;''','''    auto shadowView=shadowEligible ? vk.mipShadow.findView(id,pixels.size) : work::MipShadow::View{};
    auto* shadow=shadowView.data;''')
    edit(p,'''                if(shadow) {
                    if(exactBlocks) {''','''                if(shadow && shadowView.known(layer,level)) {
                    if(exactBlocks) {''')
    edit(p,'''                if(rect.width && rect.height) {
                    VkBufferImageCopy copy{};''','''                if(rect.width && rect.height) {
                    if(shadow && !shadowView.known(layer,level)) ++vk.counters.mipUnknownUploads;
                    VkBufferImageCopy copy{};''')
    edit(p,'''    if(shadow) {
        for(std::size_t i=0;i<count;++i) {
            const auto& u=updates[i];
            work::copyRows(shadow+u.source,u.pitch,nextBytes+u.source,u.pitch,u.rowBytes,u.rows);
        }
    } else if (tightlyPacked && vk.options.exactMipRows &&
               ((block.width==1 && block.bytes==4) || exactBlocks)) {''','''    // A miss recorded full copies of each dirty subresource. Acquire
    // storage only AFTER recording those copies, and never mark untouched
    // subresources known. Existing valid entries keep their exact bytes.
    if(!shadow && shadowEligible && vk.options.recoverPartialMipShadows && !tightlyPacked) {
        shadowView=vk.mipShadow.acquirePartial(id,pixels.size);
        shadow=shadowView.data;
        if(shadow)++vk.counters.mipPartialRecoveries;
    }
    if(shadow) {
        for(std::size_t i=0;i<count;++i) {
            const auto& u=updates[i];
            work::copyRows(shadow+u.source,u.pitch,nextBytes+u.source,u.pitch,u.rowBytes,u.rows);
            shadowView.mark(u.copy.imageSubresource.baseArrayLayer,u.copy.imageSubresource.mipLevel);
        }
    } else if (tightlyPacked && vk.options.exactMipRows &&
               ((block.width==1 && block.bytes==4) || exactBlocks)) {''')
    p=root/"bridge.cpp"
    edit(p,'''            o.protectActiveMipShadows = o.exactMipRows &&
                !gameMarker("mafia2-vulkan-v70-reference-admission.enable");''','''            o.protectActiveMipShadows = o.exactMipRows &&
                !gameMarker("mafia2-vulkan-v70-reference-admission.enable");
            o.recoverPartialMipShadows = o.exactMipRows &&
                !gameMarker("mafia2-vulkan-v72-reference-recovery.enable");''')
    edit(p,"                o.protectActiveMipShadows=false;","                o.protectActiveMipShadows=false;\n                o.recoverPartialMipShadows=false;")
    edit(p,'''            logError("V71BindingWork", line);''','''            logError("V71BindingWork", line);
            std::snprintf(line,sizeof(line),"frame=%llu partial_shadow_recoveries=%llu unknown_subresource_uploads=%llu",
                asUll(stats.frames),asUll(stats.mipPartialRecoveries-prev.mipPartialRecoveries),
                asUll(stats.mipUnknownUploads-prev.mipUnknownUploads));
            logError("V72MipRecovery",line);''')
    edit(p,"Mafia2 Vulkan V71 MeasuredBindings","Mafia2 Vulkan V72 PartialRecovery",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV70ActiveMips(options.validation);","    verifyV70ActiveMips(options.validation);\n    verifyV72PartialRecovery(options.validation);")
    print("V72: exact per-face/mip validity, recover partial cache misses without guessing untouched data")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
