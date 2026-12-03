#!/usr/bin/env python3
"""V88: opt-in 1 MiB large texture shadows, retain small cache."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
GPU_TEST=r'''
void verifyV88LargeMip(bool validation) {
    for(bool enabled:{false,true}) {
        m2vk::Options options;
        options.extent={16,16};options.validation=validation;
        options.exactMipRows=true;options.exactMipRect=true;
        options.largeMipShadows=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V88 frame");
        std::vector<std::uint8_t> data(512u*512u*4u,42);
        const auto tex=renderer.uploadTexture({{512,512}},{data.data(),data.size()});
        const std::array<std::uint32_t,6> mask{1,0,0,0,0,0};
        auto update=[&]{
            const auto before=renderer.stats().textureBytes;
            renderer.updateTexture(tex,{data.data(),data.size()},mask);
            return renderer.stats().textureBytes-before;
        };
        data[123456]^=1;
        require(update()==(enabled?4u:data.size()),"V88 changed texel upload");
        require(update()==(enabled?0u:data.size()),"V88 unchanged texture upload");
        data.back()^=1;
        require(update()==(enabled?4u:data.size()),"V88 final texel upload");
        renderer.beginPass();renderer.endPass();
        renderer.finishFrame(true);renderer.readPixels();
    }
    std::cout<<"V88: large texture transfer counts passed.\n";
}
'''
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool recoverPartialMipShadows = false;","    bool recoverPartialMipShadows = false;\n    bool largeMipShadows = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"large_mip.hpp",p.parent/"v88_large_mip.hpp")
    edit(p,'#include "v55_mip_rows.hpp"','#include "v55_mip_rows.hpp"\n#include "v88_large_mip.hpp"')
    edit(p,"    work::MipShadow mipShadow;","    work::LargeMipShadow<work::MipShadow> mipShadow;")
    edit(p,"work::MipShadow::eligible(pixels.size)","vk.mipShadow.eligible(pixels.size,vk.options.largeMipShadows)",2)
    edit(p,"vk.mipShadow.rememberInitial(id,pixels.data,pixels.size)","vk.mipShadow.rememberInitial(id,pixels.data,pixels.size,vk.options.largeMipShadows)")
    edit(p,"vk.mipShadow.remember(id,pixels.data,pixels.size)","vk.mipShadow.remember(id,pixels.data,pixels.size,vk.options.largeMipShadows)",2)
    edit(p,"vk.mipShadow.findView(id,pixels.size)","vk.mipShadow.findView(id,pixels.size,vk.options.largeMipShadows)")
    edit(p,"vk.mipShadow.acquirePartial(id,pixels.size)","vk.mipShadow.acquirePartial(id,pixels.size,vk.options.largeMipShadows)")
    p=root/"bridge.cpp"
    edit(p,'''                !gameMarker("mafia2-vulkan-v72-reference-recovery.enable");''','''                !gameMarker("mafia2-vulkan-v72-reference-recovery.enable");
            o.largeMipShadows = o.exactMipRows &&
                gameMarker("mafia2-vulkan-v88-large-mips.enable");''')
    edit(p,"                o.recoverPartialMipShadows=false;","                o.recoverPartialMipShadows=false;\n                o.largeMipShadows=false;")
    edit(p,"Mafia2 Vulkan V87 TextureLocks","Mafia2 Vulkan V88 LargeMips",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",GPU_TEST+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV72PartialRecovery(options.validation);","    verifyV72PartialRecovery(options.validation);\n    verifyV88LargeMip(options.validation);")
    print("V88: optional two-entry large texture shadow, existing exact partial transfers")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
