#!/usr/bin/env python3
"""V33: narrow store-free passes and bounded exact hot-resource caches."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def renderer(root):
    root=Path(root)
    p=root/"src/frame_work.hpp"
    edit(p,'''namespace m2vk::work {''','''namespace m2vk::work {
// Preserve the complete attachment and forbid any writes/clears. The
// bridge's existing reopen checks enforce this contract on later draws.
inline bool storeFreePass(bool forDraw, bool clear, bool query, bool preserved,
                          bool writes, bool retryReady, bool offscreen) {
    return forDraw && !clear && !query && preserved && !writes && retryReady && offscreen;
}''')
    p=root/"bridge.cpp"
    # This is deliberately separate from V24's broad fast path. Do not
    # omit any attachment, change render extent or select reduced shaders.
    edit(p,'''    bool useReadOnlyDepth = true;''','''    bool useReadOnlyDepth = true;
    bool exactTileStores = false;''')
    edit(p,'''                workReduction = false;
            }
            if (gameMarker("mafia2-vulkan-reference-uniforms.enable"))''','''                workReduction = false;
            }
            exactTileStores = !legacy && !gameMarker("mafia2-vulkan-v33-reference-stores.enable");
            if (exactTileStores)
                o.omitUnusedColorLoads = true;
            if (gameMarker("mafia2-vulkan-reference-uniforms.enable"))''')
    edit(p,'''                if (useReadOnlyDepth && retryReady(retry)) {''','''                if (exactTileStores && !useReadOnlyDepth &&
                    m2vk::work::storeFreePass(forDraw, flags != 0, bool(coverage),
                        p.keepDepth && (!packedStencil || p.keepStencil),
                        writtenAspects != 0, retryReady(retry), !p.backbuffer)) {
                    // Keep the original ATTACHMENT layout, and retain every
                    // depth/stencil aspect. STORE_OP_NONE is core in Vulkan 1.3.
                    p.skipDepthStore = true;
                    p.skipStencilStore = packedStencil && p.withStencil;
                }
                if (useReadOnlyDepth && retryReady(retry)) {''')
    edit(p,'''        renderer->beginPass(p);
        pass = true;''','''        // Zero color write mask, single preserved offscreen attachment.
        // Never discard its old contents or omit the attachment itself.
        if (exactTileStores && !p.backbuffer && colorAttachments == 1 &&
            p.outputCount == 1 && p.outputs[0].target && !drawState.blend) {
            const auto* face = surf(targets[0].p);
            const auto& retry = face->image->colorRetries[face->face];
            if (m2vk::work::storeFreePass(forDraw, flags != 0, bool(coverage),
                    p.outputs[0].keep, drawState.colorMask != 0,
                    retry.depth != p.depthTarget || renderer->frameNumber() >= retry.retryAt,
                    true))
                p.skipColorStoreMask |= 1u;
        }
        renderer->beginPass(p);
        pass = true;''')
    # The bridge sees a pending query before Renderer::beginOcclusion. Do
    # not skip its texture preparation based on a not-yet-active query.
    edit(p,'''        if (needs.pixel && !((needs.pixelColors & colorAttachments & 1u) && d.state.colorMask)) {''','''        if (needs.pixel && !coverage && !((needs.pixelColors & colorAttachments & 1u) && d.state.colorMask)) {''')
    edit(p,"Mafia2 Vulkan V32 CommunityWork","Mafia2 Vulkan V33 TileWork",2)
    p=root/"src/renderer.cpp"
    # Small direct-mapped texture metadata cache. unordered_map node
    # addresses remain valid through rehash; explicitly invalidate before
    # every successful erase. No image layout or serial is cached by value.
    edit(p,'''    std::unordered_map<Texture, TextureData> textures;
    std::vector<TextureData> retiredTextures;''','''    std::unordered_map<Texture, TextureData> textures;
    struct HotTexture { Texture id = 0; TextureData* data = nullptr; };
    std::array<HotTexture, 256> hotTextures{};
    TextureData* findHotTexture(Texture id) {
        auto& hit = hotTextures[id % hotTextures.size()];
        if (hit.data && hit.id == id) return hit.data;
        auto found = textures.find(id);
        if (found == textures.end()) return nullptr;
        hit = {id, &found->second};
        return hit.data;
    }
    void forgetHotTexture(Texture id) {
        auto& hit = hotTextures[id % hotTextures.size()];
        if (hit.id == id) hit = {};
    }
    std::vector<TextureData> retiredTextures;''')
    edit(p,'''        auto texture = textures.find(bindings[i].image);
        require(texture != textures.end(), "Shader texture binding requires a live texture");
        if (!texture->second.image.srgb)
            key.back() &= ~(1u << i);
        const auto texLayout = texture->second.layout;
        require(texture->second.defined &&
                (texLayout == VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL ||
                 texLayout == VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL),
                "Shader texture is not available for sampling");
        texture->second.serial = counters.frames + 1;
        resolved[i] = &texture->second;''','''        auto* texture = findHotTexture(bindings[i].image);
        require(texture != nullptr, "Shader texture binding requires a live texture");
        if (!texture->image.srgb)
            key.back() &= ~(1u << i);
        const auto texLayout = texture->layout;
        require(texture->defined &&
                (texLayout == VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL ||
                 texLayout == VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL),
                "Shader texture is not available for sampling");
        texture->serial = counters.frames + 1;
        resolved[i] = texture;''')
    edit(p,'''    const auto& texture = impl_->textures.at(id);
    return texture.layout != VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL &&
           texture.layout != VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL;''','''    const auto* texture = impl_->findHotTexture(id);
    require(texture != nullptr, "Invalid texture handle");
    return texture->layout != VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL &&
           texture->layout != VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL;''')
    edit(p,'''    vk.textures.erase(found);''','''    vk.forgetHotTexture(id);
    vk.textures.erase(found);''')
    edit(p,'''        vk.textures.erase(item);''','''        vk.forgetHotTexture(item->first);
        vk.textures.erase(item);''',2)
    # Exact cached descriptor identity on hot combinations. The key
    # includes every sampled image, sampler, sRGB flag and stage. A small
    # cheap index is only a hint, never a substitute for full equality.
    edit(p,'''    std::unordered_map<DescriptorKey, CachedDescriptor, KeyHash> textureDescriptors;''','''    std::unordered_map<DescriptorKey, CachedDescriptor, KeyHash> textureDescriptors;
    struct HotDescriptor { DescriptorKey key{}; CachedDescriptor* value = nullptr; };
    std::array<HotDescriptor, 128> hotDescriptors{};
    HotDescriptor& hotDescriptor(const DescriptorKey& key) {
        std::uint64_t mix = key[0] * 0x9e3779b185ebca87ull + key[1];
        // Use the first live texture (not necessarily sampler zero).
        if (key[0] & 0xffffu) {
            const auto i = __builtin_ctz(static_cast<unsigned>(key[0]) & 0xffffu);
            mix ^= key[2 + 2*i] * 0xc2b2ae3d27d4eb4full;
            mix ^= key[3 + 2*i] * 0x165667b19e3779f9ull;
        }
        return hotDescriptors[(mix >> 57) & 127];
    }
    void forgetHotDescriptor(const DescriptorKey& key) {
        auto& hit = hotDescriptor(key);
        if (hit.value && hit.key == key) hit = {};
    }''')
    edit(p,'''        textureDescriptors.erase(found);''','''        forgetHotDescriptor(key);
        textureDescriptors.erase(found);''')
    edit(p,'''    VkDescriptorSet descriptor = VK_NULL_HANDLE;
    auto found = textureDescriptors.find(key);
    if (found != textureDescriptors.end()) {
        found->second.serial = counters.frames + 1;
        descriptor = found->second.set;
        ++counters.descriptorHits;
    } else {''','''    VkDescriptorSet descriptor = VK_NULL_HANDLE;
    auto& hot = hotDescriptor(key);
    CachedDescriptor* entryHit = hot.value && hot.key == key ? hot.value : nullptr;
    if (!entryHit) {
        auto found = textureDescriptors.find(key);
        if (found != textureDescriptors.end()) entryHit = &found->second;
    }
    if (entryHit) {
        entryHit->serial = counters.frames + 1;
        descriptor = entryHit->set;
        hot = {key, entryHit};
        ++counters.descriptorHits;
    } else {''')
    edit(p,'''            textureDescriptors.emplace(key, entry);''','''            auto inserted = textureDescriptors.emplace(key, entry);
            entryHit = &inserted.first->second;''')
    edit(p,'''            textureDescriptors.erase(key);''','''            forgetHotDescriptor(key);
            textureDescriptors.erase(key);''')
    edit(p,'''        UpdateDescriptorSets(device, count, writes.data(), 0, nullptr);
        counters.descriptorWrites += count;''','''        UpdateDescriptorSets(device, count, writes.data(), 0, nullptr);
        hot = {key, entryHit};
        counters.descriptorWrites += count;''')
    (root/"tests/v33_tile.cpp").write_text(r'''
#include "../src/frame_work.hpp"
#include <cassert>
#include <cstdio>
int main() {
    unsigned cases = 0;
    for (unsigned bits=0; bits<128; ++bits) {
        const bool expected = (bits&1) && !(bits&2) && !(bits&4) &&
                              (bits&8) && !(bits&16) && (bits&32) && (bits&64);
        assert(m2vk::work::storeFreePass(bits&1,bits&2,bits&4,bits&8,
                                         bits&16,bits&32,bits&64)==expected);
        ++cases;
    }
    std::printf("V33 store decisions: %u passed\\n",cases);
}
''')
    print("V33: preserve read-only attachment backing data without stores, exact hot texture and descriptor caches")

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: tile_work.py renderer SOURCE_ROOT")
