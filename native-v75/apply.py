#!/usr/bin/env python3
"""V75: retain four exact nonoverlapping copy records, without changing GPU output."""
import argparse
from pathlib import Path
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
GPU_TEST=r'''
void verifyV75Regions(bool validation) {
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.multiRegionCopyCache=true;
        options.extendedRegionCopyCache=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V75 frame");
        const auto src=renderer.createRenderTarget({2,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto dst=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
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
        require(renderer.stats().repeatedImageCopiesSkipped-before==(enabled?1u:0u),
                "V75 four disjoint regions");
        // New source content invalidates every old source revision.
        fill(src,{0,1,0,1});
        before=renderer.stats().repeatedImageCopiesSkipped;
        copy(0);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V75 stale source");
        // Overlapping destination writes must invalidate old coverage.
        renderer.blit(src,{{0,0},{1,1}},dst,{{1,0},{1,1}},VK_FILTER_NEAREST);
        before=renderer.stats().repeatedImageCopiesSkipped;
        copy(0);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V75 stale overlap");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V75 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4) {
            const bool green=(p/4)%8<2;
            require(pixels[p]==(green?0:255)&&pixels[p+1]==(green?255:0)&&
                    pixels[p+2]==0&&pixels[p+3]==255,"V75 pixel mismatch");
        }
        return pixels;
    };
    const auto reference=run(false);
    require(reference==run(true),"V75 extended cache/reference mismatch");
    std::cout<<"V75: four-region reuse and source/overlap invalidation, identical pixels passed.\n";
}
'''
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool multiRegionCopyCache = true;",
           "    bool multiRegionCopyCache = true;\n    bool extendedRegionCopyCache = false;")
    p=root/"src/renderer.cpp"
    edit(p,"std::array<std::array<ImageCopySnapshot, 2>, 6> lastCopies{};",
           "std::array<std::array<ImageCopySnapshot, 4>, 6> lastCopies{};")
    edit(p,'''            for (auto& old : history)
                if (old.source && overlaps(old.to,to)) old = {};
            if (history[0].source) history[1] = history[0];''','''            if (!vk.options.extendedRegionCopyCache) {
                // Preserve the original two-record behavior for comparison.
                for (auto& old : history)
                    if (old.source && overlaps(old.to,to)) old = {};
                if (history[0].source) history[1] = history[0];
            } else {
                // Compact surviving records before inserting. A hole must
                // not evict an unrelated region. Invalidate all overlaps.
                std::size_t live = 0;
                for (std::size_t i=0;i<history.size();++i)
                    if (history[i].source && !overlaps(history[i].to,to))
                        history[live++] = history[i];
                for (std::size_t i=live;i<history.size();++i) history[i] = {};
                if (live == history.size()) --live;
                for (std::size_t i=live;i>0;--i) history[i] = history[i-1];
            }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");''','''            o.multiRegionCopyCache = !gameMarker("mafia2-vulkan-v54-reference-copies.enable");
            o.extendedRegionCopyCache = o.multiRegionCopyCache &&
                !gameMarker("mafia2-vulkan-v75-reference-regions.enable");''')
    edit(p,"                o.multiRegionCopyCache=false;","                o.multiRegionCopyCache=false;\n                o.extendedRegionCopyCache=false;")
    edit(p,"Mafia2 Vulkan V74 StreamPatterns","Mafia2 Vulkan V75 TransferRegions",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",GPU_TEST+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV72PartialRecovery(options.validation);","    verifyV72PartialRecovery(options.validation);\n    verifyV75Regions(options.validation);")
    print("V75: four exact transfer regions; compact survivors and retain original invalidation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
