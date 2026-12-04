#!/usr/bin/env python3
"""V111: identify actual uniform/surface paths; reversible snapshot experiment."""
import argparse
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V111 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    # Preserve the selected surface transform, extent and present mode.
    # Record them only on swapchain creation, never in the frame hot path.
    s=p.read_text()
    pattern=r"(?m)^(\s*)ci\.presentMode\s*=\s*VK_PRESENT_MODE_FIFO_KHR\s*;"
    matches=list(re.finditer(pattern,s))
    if len(matches)!=1:
        raise RuntimeError("V111 swapchain FIFO anchor")
    m=matches[0]
    s=s[:m.end()]+'''
#if defined(__ANDROID__)
    if (auto* log=std::fopen("mafia2-vulkan-surface.log","a")) {
        std::fprintf(log,"currentTransform=0x%x supportedTransforms=0x%x preTransform=0x%x extent=%ux%u images_requested=%u presentMode=%u\\n",
            unsigned(caps.currentTransform),unsigned(caps.supportedTransforms),
            unsigned(ci.preTransform),ci.imageExtent.width,ci.imageExtent.height,
            ci.minImageCount,unsigned(ci.presentMode));
        std::fclose(log);
    }
#endif'''+s[m.end():]
    p.write_text(s)
    edit(p,'''        auto* packed = shadow(replacementOffset);
        std::size_t uploadedBytes = code.uniformBytes;''','''        auto* packed = shadow(replacementOffset);
        std::size_t uploadedBytes = code.uniformBytes;
#if defined(__ANDROID__)
        // Opt-in once per thread and observed memory/size/layout class.
        // Never read uncached GPU memory just to diagnose it.
        static thread_local const bool v111Trace = [] {
            if (auto* f=std::fopen("mafia2-vulkan-v111-uniform-path.enable","rb")) {
                std::fclose(f); return true;
            }
            return false;
        }();
        unsigned v111Path=3; // full replacement fallback
        if (v111Trace) {
            static thread_local unsigned v111Seen=0;
            const unsigned memoryClass=!frame.crossFrameUniformShadow.empty()?0u:
                frame.uploads.front().buffer.hostCached?1u:2u;
            const unsigned sizeClass=code.uniformBytes<32?0u:code.uniformBytes<256?1u:
                code.uniformBytes<=4096?2u:3u;
            const bool sameLayout=replacement->layout==&layout;
            if(sameLayout && sizeClass==1 && memoryClass!=2 && !options.graphicsReference) v111Path=2;
            else if(sameLayout && sizeClass==2 && memoryClass==0) v111Path=0;
            else if(sameLayout && sizeClass==2 && memoryClass==1 && !options.graphicsReference) v111Path=1;
            const unsigned kind=memoryClass*8u+sizeClass*2u+unsigned(sameLayout);
            const unsigned bit=1u<<kind;
            if (!(v111Seen&bit)) {
                v111Seen|=bit;
                if(auto* f=std::fopen("mafia2-vulkan-uniform-path.log","a")) {
                    std::fprintf(f,"memory=%s hostCached=%u shadowBytes=%zu uniformBytes=%u sameLayout=%u reference=%u\\n",
                        memoryClass==0?"cpu-shadow":memoryClass==1?"host-cached":"uncached-no-shadow",
                        unsigned(frame.uploads.front().buffer.hostCached),frame.crossFrameUniformShadow.size(),
                        unsigned(code.uniformBytes),unsigned(replacement->layout==&layout),unsigned(options.graphicsReference));
                    std::fclose(f);
                }
            }
        }
#endif''')
    edit(p,'''        counters.uniformBytes += uploadedBytes;
        counters.uniformBytesReused += code.uniformBytes - uploadedBytes;
        result.offset = replacementOffset;''','''#if defined(__ANDROID__)
        if(v111Trace) {
            static thread_local unsigned v111Samples=0;
            static thread_local unsigned long long v111Calls[4]{},v111Logical[4]{},v111Writes[4]{};
            ++v111Calls[v111Path];
            v111Logical[v111Path]+=code.uniformBytes;
            v111Writes[v111Path]+=uploadedBytes;
            if(++v111Samples==1024) {
                if(auto* f=std::fopen("mafia2-vulkan-uniform-path.log","a")) {
                    const char* names[]={"shadow-V37","cached-V106","small-V107","full"};
                    for(unsigned i=0;i<4;++i)
                        std::fprintf(f,"path=%s replacements=%llu logicalBytes=%llu writtenBytes=%llu\\\\n",
                            names[i],v111Calls[i],v111Logical[i],v111Writes[i]);
                    std::fclose(f);
                }
                v111Samples=0;
                for(unsigned i=0;i<4;++i)v111Calls[i]=v111Logical[i]=v111Writes[i]=0;
            }
        }
#endif
        counters.uniformBytes += uploadedBytes;
        counters.uniformBytesReused += code.uniformBytes - uploadedBytes;
        result.offset = replacementOffset;''')
    # No extra per-frame filesystem lookup. Keep periodic persistence by
    # default, test a longer cadence independently of graphics and FPS.
    edit(p,'''    if (frame.serial % 1800 == 0)
        vk.savePipelineCache();''','''    static const unsigned v111SnapshotFrames=[] {
#if defined(__ANDROID__)
        if(auto* f=std::fopen("mafia2-vulkan-v111-defer-snapshot.enable","rb")) {
            std::fclose(f); return 7200u;
        }
#endif
        return 1800u;
    }();
    if (frame.serial % v111SnapshotFrames == 0)
        vk.savePipelineCache();''')
    p=root/"bridge.cpp"
    # Reference mode must also disable the V33 color-load optimization.
    edit(p,'''                exactTileStores=false;
                useReadOnlyDepth=false;''','''                exactTileStores=false;
                o.omitUnusedColorLoads=false;
                useReadOnlyDepth=false;''')
    edit(p,"Mafia2 Vulkan V110 NativeCull","Mafia2 Vulkan V111 PathAudit",2)
    print("V111: actual swapchain and uniform memory diagnostics, optional deferred snapshot, reference color-load fix")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
