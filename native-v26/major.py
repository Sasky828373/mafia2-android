#!/usr/bin/env python3
"""V26: remove repeated work, preserving V25 strict rendering semantics.

All resource reuse uses exact bytes or a monotonic revision + slot-generation
check. Do not skip scene passes or reduce resolution or texture quality.
"""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    actual=s.count(old)
    if actual!=n:
        raise RuntimeError(f"{p}: expected {n}, found {actual}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def renderer(root):
    root=Path(root); p=root/"src/renderer.cpp"
    # On a frame slot that has completed, reuse the existing packed uniform
    # bytes directly when the exact register revisions and slot generation
    # still match. No repeated hashing, CPU packing or GPU upload.
    edit(p,'''    std::uint32_t page = 0;
};

struct UniformSlice''','''    std::uint32_t page = 0;
    std::uint32_t persistentSlot = UINT32_MAX;
    std::uint64_t slotGeneration = 0;
};

struct UniformSlice''')
    edit(p,'''    std::uint64_t epoch = 0, fingerprint = 0, frame = 0;
};''','''    std::uint64_t epoch = 0, fingerprint = 0, frame = 0;
    std::uint64_t generation = 0;
};''')
    edit(p,'''    std::vector<CachedUniformData> crossFrameUniforms;''','''    std::vector<CachedUniformData> crossFrameUniforms;
    std::uint64_t uniformCacheGeneration = 0;''')
    edit(p,'''                item.frame = number;
                item.epoch = frame.uploadEpoch;
                result.offset = offset;
                return true;''','''                item.frame = number;
                item.epoch = frame.uploadEpoch;
                result.offset = offset;
                result.persistentSlot = static_cast<std::uint32_t>(&item - frame.crossFrameUniforms.data());
                result.slotGeneration = item.generation;
                return true;''')
    edit(p,'''        *replacement = {&layout, frame.uploadEpoch, fingerprint, number};''','''        *replacement = {&layout, frame.uploadEpoch, fingerprint, number, ++frame.uniformCacheGeneration};
        result.persistentSlot = static_cast<std::uint32_t>(replacement - frame.crossFrameUniforms.data());
        result.slotGeneration = replacement->generation;''')
    edit(p,'''    const bool sameFile = cached.epoch == current->uploadEpoch && cached.blocks == registers.blocks;
    auto usedRevision = registers.revision;
    if (registers.blocks && registers.revision)
        usedRevision = sameFile && registers.revision == cached.revision ? cached.usedRevision :
            uniformRevision(code, *registers.blocks);
    if (registers.revision && sameFile && cached.usedRevision == usedRevision)
        cached.revision = registers.revision;
    else
        cached = uploadUniforms(layout, code, registers, usedRevision);''','''    const bool sameRegisterFile = cached.blocks == registers.blocks;
    const bool sameFile = cached.epoch == current->uploadEpoch && sameRegisterFile;
    auto usedRevision = registers.revision;
    if (registers.blocks && registers.revision)
        usedRevision = sameRegisterFile && registers.revision == cached.revision ? cached.usedRevision :
            uniformRevision(code, *registers.blocks);
    bool retained = false;
    if (registers.blocks && registers.revision && sameRegisterFile &&
        cached.usedRevision == usedRevision && !sameFile &&
        cached.persistentSlot < current->crossFrameUniforms.size()) {
        auto& slot = current->crossFrameUniforms[cached.persistentSlot];
        if (work::persistentUniformValid(slot.layout == &layout, slot.generation,
                                        cached.slotGeneration, cached.usedRevision, usedRevision)) {
            slot.epoch = current->uploadEpoch;
            slot.frame = counters.frames + 1;
            cached.epoch = current->uploadEpoch;
            counters.uniformBytesReused += code.uniformBytes;
            counters.crossFrameUniformBytes += code.uniformBytes;
            retained = true;
        }
    }
    if (retained || (registers.revision && sameFile && cached.usedRevision == usedRevision))
        cached.revision = registers.revision;
    else
        cached = uploadUniforms(layout, code, registers, usedRevision);''')
    # CPU copies of frequently updated geometry with uncached GPU mappings.
    # Cache only the most useful bounded allocations and compare dirty
    # ranges without reading write-combined device memory. Never publish a
    # snapshot of bytes that did not actually reach the current GPU version.
    edit(p,'''    std::array<std::optional<GeometrySpare>, 2> spares{};
};''','''    std::array<std::optional<GeometrySpare>, 2> spares{};
    std::vector<std::uint8_t> cpuShadow;
};''')
    edit(p,'''    VkDeviceSize geometrySpareBytes = 0;''','''    VkDeviceSize geometrySpareBytes = 0;
    std::size_t geometryShadowBytes = 0;''')
    edit(p,'''    geometry.erase(found);
}

std::pair<VkBuffer, VkDeviceSize> Renderer::Impl::resolveGeometry''','''    geometryShadowBytes -= versions.cpuShadow.size();
    geometry.erase(found);
}

std::pair<VkBuffer, VkDeviceSize> Renderer::Impl::resolveGeometry''')
    edit(p,'''        GeometryEdits trimmed;
        if (page.hostCached) {
            const auto* old = static_cast<const std::uint8_t*>(page.mapped) + versions.active.offset;''','''        GeometryEdits trimmed;
        // A CPU shadow is exact and remains safe to read while the GPU
        // consumes the old version. Use it even if the current version
        // was rotated to a different memory type.
        const bool shadowed = versions.cpuShadow.size() == data.size;
        if (shadowed || page.hostCached) {
            const auto* old = shadowed ? versions.cpuShadow.data() :
                static_cast<const std::uint8_t*>(page.mapped) + versions.active.offset;''')
    # Existing V23 code already tests exact equality in bounded ranges.
    # For larger dirty ranges, apply exact sparse detection on the cached
    # CPU bytes only; never scan a large device mapping.
    edit(p,'''                auto first = range.first, end = range.end;
                if (end - first <= 128 * 1024) {''','''                auto first = range.first, end = range.end;
                if (shadowed && end - first > 128 * 1024 && end - first <= 1024 * 1024) {
                    if (!std::memcmp(old + first, incoming + first, end - first)) {
                        vk.counters.unchangedGeometryBytes += end - first;
                        continue;
                    }
                    // If the endpoints agree, sparse uploads often avoid
                    // a full-buffer copy; otherwise retain the fast path.
                    if (!std::memcmp(old + first, incoming + first, 256) ||
                        !std::memcmp(old + end - 256, incoming + end - 256, 256)) {
                        work::changedGeometryBlocks(old, incoming, first, end,
                            [&](std::size_t a, std::size_t b) { trimmed.add(a, b); });
                        continue;
                    }
                }
                if (end - first <= 128 * 1024) {''')
    edit(p,'''        vk.flushIndexed();
        std::optional<GeometrySpare>* available = nullptr;''','''        const auto commitShadow = [&] {
            if (shadowed)
                for (const auto& range : *edits)
                    std::memcpy(versions.cpuShadow.data() + range.first, incoming + range.first,
                                range.end - range.first);
        };
        vk.flushIndexed();
        std::optional<GeometrySpare>* available = nullptr;''')
    edit(p,'''            uploadEdits(versions.active, *edits);
            return previous;''','''            uploadEdits(versions.active, *edits);
            commitShadow();
            return previous;''')
    edit(p,'''            vk.counters.geometrySpareBytesSaved += data.size - bytes;
            return previous;''','''            vk.counters.geometrySpareBytesSaved += data.size - bytes;
            commitShadow();
            return previous;''')
    edit(p,'''        versions.active = *replacement;
        return previous;''','''        versions.active = *replacement;
        commitShadow();
        return previous;''')
    edit(p,'''    upload(*slice, 0, data.size);
    vk.counters.dynamicResidentUploads += dynamic;''','''    upload(*slice, 0, data.size);
    // Keep at most 32 MiB of ordinary CPU snapshots, never a second
    // unbounded copy of the complete GPU geometry heap.
    constexpr std::size_t ShadowBudget = 32 * 1024 * 1024;
    if (!vk.geometryPages[slice->page].buffer.hostCached &&
        data.size >= 4096 && data.size <= 1024 * 1024 &&
        data.size <= ShadowBudget - vk.geometryShadowBytes) {
        try {
            auto& shadow = vk.geometry.at(id).cpuShadow;
            shadow.assign(incoming, incoming + data.size);
            vk.geometryShadowBytes += shadow.size();
        } catch (const std::bad_alloc&) {
            // Optional cache only; the valid Vulkan buffer remains usable.
        }
    }
    vk.counters.dynamicResidentUploads += dynamic;''')
    # Strictly lossless fragment elimination. In a pass with *no* bound
    # color attachment, a shader with no discard/depth output and no alpha
    # test cannot alter any sample. Retain all other V25 strict decisions.
    # This intentionally does NOT enable the more aggressive shader
    # reduction/specialization options or change the vertex shader.
    edit(p,'''    return !options.omitUnusedFragmentShaders || state.alphaCompare != VK_COMPARE_OP_ALWAYS ||
           pixel.affectsDepthOrCoverage() || writableColors(state, colorAttachments & pixel.colors);''','''    if (work::pureDepthFragmentOmission(colorAttachments, state.alphaCompare == VK_COMPARE_OP_ALWAYS,
                                       pixel.discardsFragments, pixel.writesDepth))
        return false;
    return !options.omitUnusedFragmentShaders || state.alphaCompare != VK_COMPARE_OP_ALWAYS ||
           pixel.affectsDepthOrCoverage() || writableColors(state, colorAttachments & pixel.colors);''')
    # Stable image/descriptor identities: when a large fully updated
    # texture is no longer in flight, reupload it to its original image
    # instead of allocating a new image and all associated descriptors.
    edit(p,'''bool Renderer::needsSamplingTransition(Texture id) const {''','''bool Renderer::textureIdle(Texture id) const {
    const auto& vk = *impl_;
    const auto found = vk.textures.find(id);
    return found != vk.textures.end() && !found->second.target &&
           found->second.serial <= vk.completed;
}

bool Renderer::needsSamplingTransition(Texture id) const {''')
    edit(root/"include/m2vk.hpp",'''    bool needsSamplingTransition(Texture texture) const;''','''    bool textureIdle(Texture texture) const;
    bool needsSamplingTransition(Texture texture) const;''')
    p=root/"bridge.cpp"
    edit(p,'''        if (handle && (!fullReplacement || data.size() <= 256 * 1024)) {''','''        if (handle && (!fullReplacement || data.size() <= 256 * 1024 || renderer->textureIdle(handle))) {''')
    # Reset is a new revision, not a return to revision 1. Old uniform
    # slots must never be treated as identical after the game resets.
    edit(p,'''    m2vk::Registers bindings() const {''','''    void reset() {
        const auto next = revision + 1;
        *this = ShaderRegisters{};
        revision = next;
        blocks.floats.fill(next);
        blocks.floatBlocks.fill(next);
        blocks.ints.fill(next);
        blocks.bools.fill(next);
    }
    m2vk::Registers bindings() const {''')
    edit(p,'''            vc = {};
            pc = {};''','''            vc.reset();
            pc.reset();''')
    # Preserve content-based shader identity across D3D object recreation.
    # Exact byte equality is mandatory; hash collisions cannot alias.
    # The per-device program cache therefore bypasses expensive repeated
    # shaderKey/layout hashing and program lookup for duplicate wrappers.
    edit(p,'''template <class T, unsigned Version> struct Shader final''','''std::uint64_t canonicalShaderId(const std::vector<DWORD>& words) {
    struct Entry { std::vector<DWORD> words; std::uint64_t id; };
    static std::mutex mutex;
    static std::unordered_multimap<std::uint64_t, Entry> known;
    static std::size_t total = 0;
    constexpr std::size_t Budget = 8 * 1024 * 1024;
    std::uint64_t hash = 14695981039346656037ull;
    for (const auto word : words)
        hash = (hash ^ word) * 1099511628211ull;
    const std::lock_guard<std::mutex> lock(mutex);
    const auto range = known.equal_range(hash);
    for (auto it = range.first; it != range.second; ++it)
        if (it->second.words == words)
            return it->second.id;
    const auto id = resourceId();
    if (known.size() < 8192 && words.size() * sizeof(DWORD) <= Budget - total) {
        try {
            known.emplace(hash, Entry{words, id});
            total += words.size() * sizeof(DWORD);
        } catch (const std::bad_alloc&) {}
    }
    return id;
}
template <class T, unsigned Version> struct Shader final''')
    edit(p,'''    std::vector<DWORD> code;
    const std::uint64_t id = resourceId();''','''    std::vector<DWORD> code;
    std::uint64_t id = 0;''')
    edit(p,'''                code.assign(p, p + i);
                return;''','''                code.assign(p, p + i);
                id = canonicalShaderId(code);
                return;''')
    # Avoid per-frame query readbacks and legacy diagnostics by retaining
    # V25's diagnostic gating. Keep the existing driver pipeline cache
    # filename: the driver's validated binary entries remain reusable.
    edit(p,"Mafia2 Vulkan V25 Precision","Mafia2 Vulkan V26 MajorWork",2)
    # Share the actual decision helpers with the host-side regression test.
    edit(root/"src/frame_work.hpp",'''namespace m2vk::work {''','''namespace m2vk::work {
inline bool persistentUniformValid(bool sameLayout, std::uint64_t liveGeneration,
                                   std::uint64_t cachedGeneration, std::uint64_t cachedRevision,
                                   std::uint64_t currentRevision) {
    return sameLayout && cachedGeneration && liveGeneration == cachedGeneration &&
           cachedRevision == currentRevision;
}
inline bool pureDepthFragmentOmission(std::uint32_t attachments, bool alphaAlways,
                                     bool discards, bool writesDepth) {
    return !attachments && alphaAlways && !discards && !writesDepth;
}''')
    # Make the CPU-only tests independent of Vulkan headers.
    (root/"tests/v26_work.cpp").write_text(r'''
#include "../src/frame_work.hpp"
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <algorithm>
int main() {
    using namespace m2vk::work;
    unsigned long long cases = 0;
    for (unsigned same=0; same<2; ++same)
        for (unsigned live=0; live<16; ++live)
            for (unsigned old=0; old<16; ++old)
                for (unsigned revision=0; revision<8; ++revision)
                    for (unsigned previous=0; previous<8; ++previous) {
                        assert(persistentUniformValid(same,live,old,previous,revision)
                               == bool(same && old && live==old && previous==revision));
                        ++cases;
                    }
    for (unsigned color=0; color<16; ++color)
        for (unsigned a=0; a<2; ++a)
            for (unsigned d=0; d<2; ++d)
                for (unsigned z=0; z<2; ++z) {
                    assert(pureDepthFragmentOmission(color,a,d,z)
                           == bool(!color && a && !d && !z));
                    ++cases;
                }
    std::uint32_t seed=0x5e21be9u;
    auto random=[&] {seed=1664525u*seed+1013904223u; return seed;};
    std::vector<std::uint8_t> old(32768), next(old), result(old);
    for (unsigned trial=0; trial<4096; ++trial) {
        for (auto& b : old) b=static_cast<std::uint8_t>(random()>>24);
        next=old;
        const auto first=random()%old.size();
        const auto end=first+1+random()%(old.size()-first);
        for (unsigned n=0; n<(trial%128); ++n)
            next[first+random()%(end-first)]^=static_cast<std::uint8_t>(1+(random()%255));
        result=old;
        changedGeometryBlocks(old.data(),next.data(),first,end,
            [&](std::size_t a,std::size_t b) {
                assert(a>=first && b<=end && a<b);
                std::copy(next.begin()+a,next.begin()+b,result.begin()+a);
            });
        assert(result==next);
        ++cases;
    }
    std::printf("V26 work-decision and exact changed-range checks: %llu passed\n",cases);
}
''')
    print("V26: persistent uniform slots, exact geometry shadow, canonical shader IDs, idle image reuse, lossless depth-only fast path")

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: major.py renderer SOURCE_ROOT")
