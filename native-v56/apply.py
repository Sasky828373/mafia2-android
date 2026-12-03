#!/usr/bin/env python3
"""V56 exact dirty-texel bounding rectangles for the V55 uploaded-byte cache."""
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
    edit(p,"    bool exactMipRows = false;","    bool exactMipRows = false;\n    bool exactMipRect = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"rect.hpp",p.parent/"v56_rect.hpp")
    edit(p,'#include "v55_mip_rows.hpp"','#include "v55_mip_rows.hpp"\n#include "v56_rect.hpp"')
    edit(p,'''    struct Update {
        VkBufferImageCopy copy;
        std::size_t source;
        std::size_t bytes;
    };''','''    struct Update {
        VkBufferImageCopy copy;
        std::size_t source;
        std::size_t bytes;
        std::size_t pitch,rowBytes,rows;
    };''')
    edit(p,'''                const auto band=shadow ? work::changedRows(shadow+consumed,nextBytes+consumed,pitch,rows)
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
                }''','''                work::ChangedRect rect{0,0,cols,rows};
                if(shadow) {
                    if(vk.options.exactMipRect)
                        rect=work::changedRect4(shadow+consumed,nextBytes+consumed,cols,rows);
                    else {
                        const auto band=work::changedRows(shadow+consumed,nextBytes+consumed,pitch,rows);
                        rect={0,band.first,cols,band.count};
                    }
                }
                if(rect.width && rect.height) {
                    VkBufferImageCopy copy{};
                    copy.bufferOffset = alignUp(stagingBytes, alignment);
                    copy.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, level, layer, 1};
                    copy.imageExtent = extent;
                    // Shadow is available only for uncompressed 4-byte formats.
                    // Compressed fallback retains the original full texel extent.
                    if(shadow) {
                        copy.imageOffset.x=static_cast<std::int32_t>(rect.x);
                        copy.imageOffset.y=static_cast<std::int32_t>(rect.y);
                        copy.imageExtent.width=static_cast<std::uint32_t>(rect.width);
                        copy.imageExtent.height=static_cast<std::uint32_t>(rect.height);
                    }
                    const auto rowBytes=rect.width*block.bytes;
                    const auto transferBytes=rect.height*rowBytes;
                    updates[count++] = {copy, consumed+rect.y*pitch+rect.x*block.bytes,
                                        transferBytes,pitch,rowBytes,rect.height};
                    stagingBytes = copy.bufferOffset + transferBytes;
                    changed += transferBytes;
                }''')
    edit(p,'''        if (!tightlyPacked)
            std::memcpy(slice.data + update.copy.bufferOffset, source + update.source, update.bytes);''',
         '''        if (!tightlyPacked)
            work::copyRows(slice.data + update.copy.bufferOffset,update.rowBytes,
                           source + update.source,update.pitch,update.rowBytes,update.rows);''')
    edit(p,'''    if(shadow)
        for(std::size_t i=0;i<count;++i)
            std::memcpy(shadow+updates[i].source,nextBytes+updates[i].source,updates[i].bytes);''',
         '''    if(shadow)
        for(std::size_t i=0;i<count;++i) {
            const auto& u=updates[i];
            work::copyRows(shadow+u.source,u.pitch,nextBytes+u.source,u.pitch,u.rowBytes,u.rows);
        }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.exactMipRows = !gameMarker("mafia2-vulkan-v55-reference-mips.enable");''',
         '''            o.exactMipRows = !gameMarker("mafia2-vulkan-v55-reference-mips.enable");
            o.exactMipRect = o.exactMipRows && !gameMarker("mafia2-vulkan-v56-reference-rect.enable");''')
    edit(p,'''                o.exactMipRows=false;''','''                o.exactMipRows=false;
                o.exactMipRect=false;''')
    edit(p,"Mafia2 Vulkan V55 ExactMipRows","Mafia2 Vulkan V56 ExactMipRect",2)
    p=root/"tests/smoke.cpp"
    edit(p,'''void verifyV55MipRows(const m2vk::VertexLayout& layout,bool validation) {
    auto run=[&](bool enabled) {''','''void verifyV55MipRows(const m2vk::VertexLayout& layout,bool validation) {
    auto run=[&](bool enabled,bool rectangles) {''')
    edit(p,'''        options.exactMipRows=enabled;''','''        options.exactMipRows=enabled;
        options.exactMipRect=rectangles;''')
    edit(p,'''        require(renderer.stats().textureBytes-before==(enabled?32u:256u),"V55 shadow update bytes");
        renderer.beginPass();''','''        require(renderer.stats().textureBytes-before==(enabled?32u:256u),"V55 shadow update bytes");
        before=renderer.stats().textureBytes;
        data[(2*8+5)*4+2]=123;
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-before==(rectangles?4u:enabled?32u:256u),"V56 single texel bytes");
        before=renderer.stats().textureBytes;
        for(unsigned y=4;y<6;++y)for(unsigned x=2;x<4;++x)
            data[(y*8+x)*4+1]=111;
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-before==(rectangles?16u:enabled?64u:256u),"V56 packed rectangle bytes");
        before=renderer.stats().textureBytes;
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-before==(enabled?0u:256u),"V56 rectangle shadow retained");
        renderer.beginPass();''')
    edit(p,'''    require(run(false)==run(true),"V55 exact row update pixel mismatch");''',
         '''    const auto reference=run(false,false);
    require(reference==run(true,false),"V55 exact row update pixel mismatch");
    require(reference==run(true,true),"V56 exact rectangle update pixel mismatch");''')
    print("V56: exact dirty rectangles with packed staging; original full mip barriers retained")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
