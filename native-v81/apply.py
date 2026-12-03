#!/usr/bin/env python3
"""V81: keep frequently reused exact copy history entries resident."""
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
void verifyV81HotRegions(bool validation) {
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={10,4};
        options.validation=validation;
        options.multiRegionCopyCache=true;
        options.extendedRegionCopyCache=true;
        options.promoteRegionCopyHits=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V81 frame");
        const auto src=renderer.createRenderTarget({2,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto dst=renderer.createRenderTarget({10,4},VK_FORMAT_R8G8B8A8_UNORM);
        auto fill=[&](m2vk::Texture image,std::array<float,4> color) {
            m2vk::Pass pass;
            pass.backbuffer=false;
            pass.withDepth=false;
            pass.outputCount=1;
            pass.outputs[0].target=image;
            pass.outputs[0].clearColor=color;
            pass.outputs[0].sampleAfter=false;
            renderer.beginPass(pass);renderer.endPass();
        };
        fill(src,{1,0,0,1});
        fill(dst,{0,0,0,1});
        auto copy=[&](int x) {
            renderer.blit(src,{},dst,{{x,0},{2,4}},VK_FILTER_NEAREST);
        };
        for(int x=0;x<8;x+=2)copy(x);
        auto before=renderer.stats().repeatedImageCopiesSkipped;
        copy(0);
        require(renderer.stats().repeatedImageCopiesSkipped==before+1,"V81 initial hit");
        copy(8);
        before=renderer.stats().repeatedImageCopiesSkipped;
        copy(0);
        require(renderer.stats().repeatedImageCopiesSkipped-before==(enabled?1u:0u),
                "V81 hot region must survive cold insertion");
        fill(src,{0,1,0,1});
        before=renderer.stats().repeatedImageCopiesSkipped;
        copy(0);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V81 stale source");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==10*4*4,"V81 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4) {
            const bool green=(p/4)%10<2;
            require(pixels[p]==(green?0:255)&&pixels[p+1]==(green?255:0)&&
                    pixels[p+2]==0&&pixels[p+3]==255,"V81 pixel mismatch");
        }
        return pixels;
    };
    const auto reference=run(false);
    require(reference==run(true),"V81 copy history reference mismatch");
    std::cout<<"V81: hot-region retention, source invalidation and exact pixels passed.\n";
}
'''
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool extendedRegionCopyCache = false;",
           "    bool extendedRegionCopyCache = false;\n    bool promoteRegionCopyHits = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"promote.hpp",p.parent/"v81_promote.hpp")
    edit(p,'#include "v66_hot.hpp"','#include "v66_hot.hpp"\n#include "v81_promote.hpp"')
    edit(p,"        for (const auto& last : dst->lastCopies[toLayer]) {",
           """        auto& copyHistory = dst->lastCopies[toLayer];
        for (std::size_t copyIndex=0;copyIndex<copyHistory.size();++copyIndex) {
            const auto& last=copyHistory[copyIndex];""")
    edit(p,'''                if (!exact && contained) ++vk.counters.containedCopySkips;
                ++vk.counters.repeatedImageCopiesSkipped;''','''                if (!exact && contained) ++vk.counters.containedCopySkips;
                if (vk.options.extendedRegionCopyCache && vk.options.promoteRegionCopyHits)
                    work::promoteCopyRecord(copyHistory,copyIndex);
                ++vk.counters.repeatedImageCopiesSkipped;''')
    p=root/"bridge.cpp"
    edit(p,'''                !gameMarker("mafia2-vulkan-v75-reference-regions.enable");''','''                !gameMarker("mafia2-vulkan-v75-reference-regions.enable");
            o.promoteRegionCopyHits = o.extendedRegionCopyCache &&
                !gameMarker("mafia2-vulkan-v81-reference-promotion.enable");''')
    edit(p,"                o.extendedRegionCopyCache=false;","                o.extendedRegionCopyCache=false;\n                o.promoteRegionCopyHits=false;")
    edit(p,"Mafia2 Vulkan V80 RegisterPairs","Mafia2 Vulkan V81 HotRegions",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",GPU_TEST+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV76ClearRegions(options.validation);","    verifyV76ClearRegions(options.validation);\n    verifyV81HotRegions(options.validation);")
    print("V81: promote validated copy hits without adding storage or changing invalidation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
