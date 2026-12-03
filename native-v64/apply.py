#!/usr/bin/env python3
"""V64: retain all CPU shadow update records when Vulkan cube copies merge."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    edit(p,'''    if (tightlyPacked && texture.mipLevels == 1) {
        copies[0].imageSubresource.layerCount = layers;
        count = 1;
    }
    vk.submitImageBarriers(barrierCount, barriers.data());
    vk.CmdCopyBufferToImage(vk.current->cmd, slice.buffer, texture.image.handle,
        VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, count, copies.data());''','''    // Keep count as the number of logical subresource updates. The
    // Vulkan command may merge six faces into one region, but CPU shadow
    // bookkeeping still needs every face.
    auto regionCount = count;
    if (tightlyPacked && texture.mipLevels == 1) {
        copies[0].imageSubresource.layerCount = layers;
        regionCount = 1;
    }
    vk.submitImageBarriers(barrierCount, barriers.data());
    vk.CmdCopyBufferToImage(vk.current->cmd, slice.buffer, texture.image.handle,
        VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, regionCount, copies.data());''')
    edit(p,'''    if(shadow)
        for(std::size_t i=0;i<count;++i) {
            const auto& u=updates[i];
            work::copyRows(shadow+u.source,u.pitch,nextBytes+u.source,u.pitch,u.rowBytes,u.rows);
        }''','''    if(shadow) {
        for(std::size_t i=0;i<count;++i) {
            const auto& u=updates[i];
            work::copyRows(shadow+u.source,u.pitch,nextBytes+u.source,u.pitch,u.rowBytes,u.rows);
        }
    } else if (tightlyPacked && vk.options.exactMipRows &&
               ((block.width==1 && block.bytes==4) || exactBlocks)) {
        // The entire texture was just copied (all faces and mips).
        // Re-seed an evicted shadow only when every byte is known to have
        // reached the command stream. No readback or additional GPU work.
        // Partial cache misses cannot establish full-image identity.
        vk.mipShadow.remember(id,pixels.data,pixels.size);
    }''')
    p=root/"bridge.cpp"
    edit(p,"Mafia2 Vulkan V63 CullWork","Mafia2 Vulkan V64 CubeShadow",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"cube_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV57Blocks(layout,options.validation);","    verifyV57Blocks(layout,options.validation);\n    verifyV64CubeShadow(options.validation);")
    print("V64: preserve every cube-face shadow update; re-seed only complete cache-miss uploads")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
