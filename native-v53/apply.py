#!/usr/bin/env python3
"""V53: exact redundant attachment-aspect clears and unchanged mip uploads."""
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
    edit(p,"    bool exactRepeatedClears = true;","    bool exactRepeatedClears = true;\n    bool perAspectClears = true;")
    p=root/"src/renderer.cpp"
    edit(p,'''    } lastClear;
    void flushIndexed();''','''    } lastClear;
    std::array<LastClear,3> aspectClears{};
    void forgetClears() {
        lastClear = {};
        aspectClears = {};
    }
    void flushIndexed();''')
    edit(p,"    vk.lastClear = {};","    vk.forgetClears();")
    edit(p,"    lastClear.aspects = 0;","    forgetClears();")
    edit(p,"    vk.lastClear.aspects = 0;","    vk.forgetClears();")
    edit(p,'''    const VkImageAspectFlags aspects =
        (color && vk.renderColorAttachments ? VK_IMAGE_ASPECT_COLOR_BIT : 0) |''',
         '''    VkImageAspectFlags aspects =
        (color && vk.renderColorAttachments ? VK_IMAGE_ASPECT_COLOR_BIT : 0) |''')
    edit(p,'''    std::array<VkClearAttachment, 5> attachments{};
    std::uint32_t used = 0;''','''    // Independent aspect records survive clears of other aspects, but
    // never a draw, pass boundary or attachment change. A partially
    // overlapping or different-value clear replaces only its own record.
    if (vk.options.exactRepeatedClears && vk.options.perAspectClears) {
        constexpr VkImageAspectFlags bits[] = {
            VK_IMAGE_ASPECT_COLOR_BIT, VK_IMAGE_ASPECT_DEPTH_BIT, VK_IMAGE_ASPECT_STENCIL_BIT};
        for (unsigned i=0;i<3;++i) {
            const auto bit=bits[i];
            if (!(aspects & bit)) continue;
            const auto& c=vk.aspectClears[i];
            if (!(c.aspects & bit) ||
                !work::contains(c.rect.offset.x,c.rect.offset.y,c.rect.extent.width,c.rect.extent.height,
                                rect.offset.x,rect.offset.y,rect.extent.width,rect.extent.height))
                continue;
            const bool same = i==0 ? !std::memcmp(c.color.data(),value.data(),sizeof(value)) :
                i==1 ? !std::memcmp(&c.depth,&depthValue,sizeof(depthValue)) : c.stencil==stencilValue;
            if (same) aspects &= ~bit;
        }
        if (!aspects) {
            ++vk.counters.repeatedClearsSkipped;
            return;
        }
        color = (aspects & VK_IMAGE_ASPECT_COLOR_BIT)!=0;
        depth = (aspects & VK_IMAGE_ASPECT_DEPTH_BIT)!=0;
        stencil = (aspects & VK_IMAGE_ASPECT_STENCIL_BIT)!=0;
    }
    std::array<VkClearAttachment, 5> attachments{};
    std::uint32_t used = 0;''')
    edit(p,'''        vk.lastClear = {rect, value, depthValue, stencilValue, aspects};''','''        vk.lastClear = {rect, value, depthValue, stencilValue, aspects};
        if (vk.options.perAspectClears) {
            constexpr VkImageAspectFlags bits[] = {
                VK_IMAGE_ASPECT_COLOR_BIT, VK_IMAGE_ASPECT_DEPTH_BIT, VK_IMAGE_ASPECT_STENCIL_BIT};
            for(unsigned i=0;i<3;++i)
                if(aspects & bits[i]) vk.aspectClears[i]=vk.lastClear;
        }''')
    p=root/"bridge.cpp"
    edit(p,'''    int locked = -1;
    bool read = false;
    Pixels(''','''    int locked = -1;
    bool read = false;
    // At most one bounded subresource snapshot while this image is locked.
    // No persistent duplicate texture cache.
    std::vector<unsigned char> lockedSnapshot;
    Pixels(''')
    edit(p,'''        read = flags & D3DLOCK_READONLY;
        return D3D_OK;
    }
    HRESULT unlock(UINT i, UINT face = 0) {''','''        read = flags & D3DLOCK_READONLY;
        // A writable lock does not necessarily change any data. Snapshot
        // only already-uploaded, clean, small mips. DISCARD/NOOVERWRITE
        // retain the original behavior. Compare the entire mip, even for
        // a rectangular lock, so writes beyond the requested rect count.
#if defined(__ANDROID__)
        static const bool reference =
            gameMarker("mafia2-gfx-reference.enable") ||
            gameMarker("mafia2-vulkan-v53-reference-textures.enable");
#else
        // gameMarker is Android-specific. Host pixel regression must
        // exercise the optimized path, without requiring Android helpers.
        constexpr bool reference = false;
#endif
        if (!reference && handle && !dirty && !read &&
            !(flags & (D3DLOCK_DISCARD | D3DLOCK_NOOVERWRITE))) {
            const auto end = sub+1 < offsets.size() ? offsets[sub+1] : data.size();
            const auto length = end-offsets[sub];
            if (length && length<=64*1024) {
                try {
                    lockedSnapshot.assign(data.data()+offsets[sub],data.data()+end);
                } catch (const std::bad_alloc&) {
                    lockedSnapshot.clear(); // original upload fallback
                }
            }
        }
        return D3D_OK;
    }
    HRESULT unlock(UINT i, UINT face = 0) {''')
    edit(p,'''        if (!read) {
            dirty = true;
            dirtyMips[face] |= 1u << i;
        }
        locked = -1;''','''        if (!read) {
            const auto sub=face*levels+i;
            const auto end=sub+1<offsets.size()?offsets[sub+1]:data.size();
            const auto length=end-offsets[sub];
            const bool unchanged=handle && !dirty && !lockedSnapshot.empty() &&
                lockedSnapshot.size()==length &&
                !std::memcmp(lockedSnapshot.data(),data.data()+offsets[sub],length);
            if(!unchanged) {
                dirty = true;
                dirtyMips[face] |= 1u << i;
            }
        }
        std::vector<unsigned char>().swap(lockedSnapshot);
        locked = -1;''')
    edit(p,'''            o.exactRepeatedClears = !gameMarker("mafia2-vulkan-v48-reference-clears.enable");''','''            o.exactRepeatedClears = !gameMarker("mafia2-vulkan-v48-reference-clears.enable");
            o.perAspectClears = !gameMarker("mafia2-vulkan-v53-reference-aspects.enable");''')
    edit(p,"Mafia2 Vulkan V52 NativeAudioIO","Mafia2 Vulkan V53 ExactGPU",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"clear_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV48Work(layout, options.validation);","    verifyV48Work(layout, options.validation);\n    verifyV53Aspects(layout, options.validation);")
    p=root/"tests/bridge.cpp"
    edit(p,'''    assert(testRenderer(device)->stats().textureBytes - bytesBefore == 4 * 2 * 4);

    wrongShape->Release();''','''    assert(testRenderer(device)->stats().textureBytes - bytesBefore == 4 * 2 * 4);
    // A real writable lock that does not alter a single byte must not
    // transfer a second copy of this mip or change the sampled pixels.
    const auto unchangedBytes = testRenderer(device)->stats().textureBytes;
    assert(SUCCEEDED(destination->LockRect(0, &lock, nullptr, 0)));
    std::memset(lock.pBits, 0x44, size_t(lock.Pitch)*2);
    assert(SUCCEEDED(destination->UnlockRect(0)));
    sample(0x44);
    assert(testRenderer(device)->stats().textureBytes == unchangedBytes);
    // A changed final byte in a mip must still trigger the full upload.
    assert(SUCCEEDED(destination->LockRect(0, &lock, nullptr, 0)));
    std::memset(lock.pBits, 0x66, size_t(lock.Pitch)*2);
    assert(SUCCEEDED(destination->UnlockRect(0)));
    sample(0x66);
    assert(testRenderer(device)->stats().textureBytes - unchangedBytes == 4*2*4);

    wrongShape->Release();''')
    print("V53: exact per-aspect clears, bounded unchanged-mip elimination, Vulkan pixel and upload regressions")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
