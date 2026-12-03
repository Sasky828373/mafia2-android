#!/usr/bin/env python3
"""V57 byte-exact compressed-block partial transfers on the existing graphics queue."""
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
    edit(p,"    bool exactMipRect = false;","    bool exactMipRect = false;\n    bool exactBlockRect = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"blocks.hpp",p.parent/"v57_blocks.hpp")
    edit(p,'#include "v56_rect.hpp"','#include "v56_rect.hpp"\n#include "v57_blocks.hpp"')
    edit(p,'''    if(vk.options.exactMipRows && block.width==1 && block.bytes==4)
        vk.mipShadow.remember(id,pixels.data,pixels.size);''','''    if(vk.options.exactMipRows && ((block.width==1 && block.bytes==4) ||
        (vk.options.exactMipRect && vk.options.exactBlockRect && block.width==4 &&
         (block.bytes==8 || block.bytes==16))))
        vk.mipShadow.remember(id,pixels.data,pixels.size);''')
    edit(p,'''    auto* shadow = vk.options.exactMipRows && block.width==1 && block.bytes==4 ?
        vk.mipShadow.find(id,pixels.size) : nullptr;''','''    const bool exactBlocks=vk.options.exactMipRect && vk.options.exactBlockRect &&
        block.width==4 && (block.bytes==8 || block.bytes==16);
    auto* shadow = vk.options.exactMipRows && ((block.width==1 && block.bytes==4) || exactBlocks) ?
        vk.mipShadow.find(id,pixels.size) : nullptr;''')
    edit(p,'''                    if(vk.options.exactMipRect)
                        rect=work::changedRect4(shadow+consumed,nextBytes+consumed,cols,rows);
                    else {''','''                    if(exactBlocks) {
                        const auto b=work::changedBlocks(shadow+consumed,nextBytes+consumed,cols,rows,block.bytes);
                        rect={b.x,b.y,b.width,b.height};
                    } else if(vk.options.exactMipRect)
                        rect=work::changedRect4(shadow+consumed,nextBytes+consumed,cols,rows);
                    else {''')
    edit(p,'''                    // Shadow is available only for uncompressed 4-byte formats.
                    // Compressed fallback retains the original full texel extent.
                    if(shadow) {
                        copy.imageOffset.x=static_cast<std::int32_t>(rect.x);
                        copy.imageOffset.y=static_cast<std::int32_t>(rect.y);
                        copy.imageExtent.width=static_cast<std::uint32_t>(rect.width);
                        copy.imageExtent.height=static_cast<std::uint32_t>(rect.height);
                    }''','''                    // Staging offsets/strides are in bytes; Vulkan image
                    // offsets/extents are in texels. For BC, use whole 4x4
                    // blocks except that the final edge is clipped to the
                    // actual mip size. Existing graphics queue guarantees
                    // transfer granularity 1 block. No recompression.
                    if(shadow) {
                        const auto area=work::texelRect({rect.x,rect.y,rect.width,rect.height},
                                                       extent.width,extent.height,block.width);
                        copy.imageOffset.x=static_cast<std::int32_t>(area.x);
                        copy.imageOffset.y=static_cast<std::int32_t>(area.y);
                        copy.imageExtent.width=static_cast<std::uint32_t>(area.width);
                        copy.imageExtent.height=static_cast<std::uint32_t>(area.height);
                    }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.exactMipRect = o.exactMipRows && !gameMarker("mafia2-vulkan-v56-reference-rect.enable");''',
         '''            o.exactMipRect = o.exactMipRows && !gameMarker("mafia2-vulkan-v56-reference-rect.enable");
            o.exactBlockRect = o.exactMipRect && !gameMarker("mafia2-vulkan-v57-reference-blocks.enable");''')
    edit(p,'''                o.exactMipRect=false;''','''                o.exactMipRect=false;
                o.exactBlockRect=false;''')
    edit(p,"Mafia2 Vulkan V56 ExactMipRect","Mafia2 Vulkan V57 ExactBlock",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV55MipRows(layout,options.validation);","    verifyV55MipRows(layout,options.validation);\n    verifyV57Blocks(layout,options.validation);")
    print("V57: exact BC block rectangles, clipped mip edges and original subresource synchronization")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
