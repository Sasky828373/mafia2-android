#!/usr/bin/env python3
"""V55 exact row-band uploads, bounded uploaded-byte shadow."""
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
    edit(p,"    bool multiRegionCopyCache = true;",
           "    bool multiRegionCopyCache = true;\n    bool exactMipRows = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"mip_rows.hpp",p.parent/"v55_mip_rows.hpp")
    edit(p,'#include "v49_trace.hpp"','#include "v49_trace.hpp"\n#include "v55_mip_rows.hpp"')
    edit(p,"    work::GraphicsTrace graphicsTrace;","    work::GraphicsTrace graphicsTrace;\n    work::MipShadow mipShadow;")
    edit(p,'''    ++vk.nextTexture;
    vk.counters.textureBytes += pixels.size;''','''    ++vk.nextTexture;
    // Only the exact bytes recorded by the initial successful upload.
    if(vk.options.exactMipRows && block.width==1 && block.bytes==4)
        vk.mipShadow.remember(id,pixels.data,pixels.size);
    vk.counters.textureBytes += pixels.size;''')
    edit(p,'''    struct Update {
        VkBufferImageCopy copy;
        std::size_t source;
        std::size_t bytes;
    };''','''    auto* shadow = vk.options.exactMipRows && block.width==1 && block.bytes==4 ?
        vk.mipShadow.find(id,pixels.size) : nullptr;
    const auto* nextBytes=static_cast<const unsigned char*>(pixels.data);
    struct Update {
        VkBufferImageCopy copy;
        std::size_t source;
        std::size_t bytes;
    };''')
    edit(p,'''            if (dirtyMips[layer] & (1u << level)) {
                VkBufferImageCopy copy{};
                copy.bufferOffset = alignUp(stagingBytes, alignment);
                copy.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, level, layer, 1};
                copy.imageExtent = extent;
                updates[count++] = {copy, consumed, bytes};
                stagingBytes = copy.bufferOffset + bytes;
                changed += bytes;
            }''','''            if (dirtyMips[layer] & (1u << level)) {
                const auto pitch=cols*block.bytes;
                // Only uncompressed 4-byte formats use row bands. Full
                // subresource barriers are retained, even for one row.
                const auto band=shadow ? work::changedRows(shadow+consumed,nextBytes+consumed,pitch,rows)
                    : work::ChangedRows{0,rows};
                if(band.count) {
                    VkBufferImageCopy copy{};
                    copy.bufferOffset = alignUp(stagingBytes, alignment);
                    copy.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, level, layer, 1};
                    copy.imageExtent = extent;
                    if(shadow) {
                        copy.imageOffset.y=static_cast<std::int32_t>(band.first);
                        copy.imageExtent.height=static_cast<std::uint32_t>(band.count);
                    }
                    const auto transferBytes=band.count*pitch;
                    updates[count++] = {copy, consumed+band.first*pitch, transferBytes};
                    stagingBytes = copy.bufferOffset + transferBytes;
                    changed += transferBytes;
                }
            }''')
    edit(p,'''    require(consumed == pixels.size, "Texture update contains additional data");
    if (!count)
        return;''','''    require(consumed == pixels.size, "Texture update contains additional data");
    if (!count) {
        if(shadow)vk.counters.textureUpdateBytesAvoided += consumed;
        return;
    }''')
    edit(p,'''    vk.counters.textureUpdateBytes += changed;''','''    // Commit shadow updates only after all corresponding GPU commands
    // are recorded; do not copy non-dirty source subresources into it.
    if(shadow)
        for(std::size_t i=0;i<count;++i)
            std::memcpy(shadow+updates[i].source,nextBytes+updates[i].source,updates[i].bytes);
    vk.counters.textureUpdateBytes += changed;''')
    edit(p,'''    vk.forgetHotTexture(id);
    vk.textures.erase(found);''','''    vk.mipShadow.forget(id);
    vk.forgetHotTexture(id);
    vk.textures.erase(found);''')
    p=root/"bridge.cpp"
    edit(p,'''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");''','''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");
            o.exactMipRows = !gameMarker("mafia2-vulkan-v55-reference-mips.enable");''')
    edit(p,'''                o.multiRegionCopyCache=false;''','''                o.multiRegionCopyCache=false;
                o.exactMipRows=false;''')
    edit(p,"Mafia2 Vulkan V54 ExactTransfers","Mafia2 Vulkan V55 ExactMipRows",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV54Regions(options.validation);","    verifyV54Regions(options.validation);\n    verifyV55MipRows(layout,options.validation);")
    print("V55: exact bounded mip row updates, original subresource barriers")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
