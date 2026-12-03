#!/usr/bin/env python3
"""V76: exact disjoint attachment clear history, independent for each aspect."""
import argparse
from pathlib import Path
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
GPU_TEST=r'''
void verifyV76ClearRegions(bool validation) {
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.exactRepeatedClears=true;
        options.perAspectClears=true;
        options.extendedClearRegions=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V76 frame");
        renderer.beginPass();
        const VkRect2D left{{0,0},{4,4}},right{{4,0},{4,4}},overlap{{2,0},{1,4}};
        const std::array<float,4> red{1,0,0,1},green{0,1,0,1},blue{0,0,1,1};
        auto clear=[&](VkRect2D rect,const std::array<float,4>& color) {
            renderer.clear(rect,true,color,false,1,false,0);
        };
        clear(left,red);clear(right,green);
        auto before=renderer.stats().repeatedClearsSkipped;
        clear(left,red);
        require(renderer.stats().repeatedClearsSkipped-before==(enabled?1u:0u),
                "V76 disjoint clear reuse");
        clear(overlap,blue);
        before=renderer.stats().repeatedClearsSkipped;
        clear(left,red);
        require(renderer.stats().repeatedClearsSkipped==before,"V76 overlap must execute");
        renderer.endPass();
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V76 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4) {
            const bool r=(p/4)%8<4;
            require(pixels[p]==(r?255:0)&&pixels[p+1]==(r?0:255)&&
                    pixels[p+2]==0&&pixels[p+3]==255,"V76 pixel mismatch");
        }
        return pixels;
    };
    const auto reference=run(false);
    require(reference==run(true),"V76 clear-region reference mismatch");
    std::cout<<"V76: disjoint clear reuse, overlap invalidation and exact pixels passed.\n";
}
'''
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool perAspectClears = true;",
           "    bool perAspectClears = true;\n    bool extendedClearRegions = false;")
    p=root/"src/renderer.cpp"
    edit(p,"    std::array<LastClear,3> aspectClears{};",
           "    std::array<LastClear,3> aspectClears{};\n    std::array<LastClear,3> olderAspectClears{};")
    edit(p,"        aspectClears = {};","        aspectClears = {};\n        olderAspectClears = {};")
    edit(p,'''            const auto& c=vk.aspectClears[i];
            if (!(c.aspects & bit) ||
                !work::contains(c.rect.offset.x,c.rect.offset.y,c.rect.extent.width,c.rect.extent.height,
                                rect.offset.x,rect.offset.y,rect.extent.width,rect.extent.height))
                continue;
            const bool same = i==0 ? !std::memcmp(c.color.data(),value.data(),sizeof(value)) :
                i==1 ? !std::memcmp(&c.depth,&depthValue,sizeof(depthValue)) : c.stencil==stencilValue;
            if (same) aspects &= ~bit;''','''            const auto matches=[&](const auto& c) {
                if (!(c.aspects & bit) ||
                    !work::contains(c.rect.offset.x,c.rect.offset.y,c.rect.extent.width,c.rect.extent.height,
                                    rect.offset.x,rect.offset.y,rect.extent.width,rect.extent.height))
                    return false;
                return i==0 ? !std::memcmp(c.color.data(),value.data(),sizeof(value)) :
                    i==1 ? !std::memcmp(&c.depth,&depthValue,sizeof(depthValue)) : c.stencil==stencilValue;
            };
            if (matches(vk.aspectClears[i]) ||
                (vk.options.extendedClearRegions && matches(vk.olderAspectClears[i]))) aspects &= ~bit;''')
    edit(p,'''            for(unsigned i=0;i<3;++i)
                if(aspects & bits[i]) vk.aspectClears[i]=vk.lastClear;''','''            const auto overlaps=[](const VkRect2D& a,const VkRect2D& b) {
                return std::int64_t(a.offset.x)<std::int64_t(b.offset.x)+b.extent.width &&
                       std::int64_t(b.offset.x)<std::int64_t(a.offset.x)+a.extent.width &&
                       std::int64_t(a.offset.y)<std::int64_t(b.offset.y)+b.extent.height &&
                       std::int64_t(b.offset.y)<std::int64_t(a.offset.y)+a.extent.height;
            };
            for(unsigned i=0;i<3;++i) {
                if(!(aspects & bits[i]))continue;
                auto& recent=vk.aspectClears[i];
                auto& older=vk.olderAspectClears[i];
                if(vk.options.extendedClearRegions) {
                    if((older.aspects & bits[i]) && overlaps(older.rect,rect))older={};
                    if((recent.aspects & bits[i]) && !overlaps(recent.rect,rect))older=recent;
                } else older={};
                recent=vk.lastClear;
            }''')
    p=root/"bridge.cpp"
    edit(p,'''            o.perAspectClears = !gameMarker("mafia2-vulkan-v53-reference-aspects.enable");''','''            o.perAspectClears = !gameMarker("mafia2-vulkan-v53-reference-aspects.enable");
            o.extendedClearRegions = o.perAspectClears &&
                !gameMarker("mafia2-vulkan-v76-reference-clear-regions.enable");''')
    # Existing graphics-reference mode disables exactRepeatedClears, which
    # gates both history paths; no additional reference anchor is required.
    edit(p,"Mafia2 Vulkan V75 TransferRegions","Mafia2 Vulkan V76 ClearRegions",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",GPU_TEST+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV75Regions(options.validation);","    verifyV75Regions(options.validation);\n    verifyV76ClearRegions(options.validation);")
    print("V76: exact disjoint clear history per aspect; original draw/pass invalidation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
