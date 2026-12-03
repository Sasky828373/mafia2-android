#!/usr/bin/env python3
"""V66: exact two-way texture descriptor hot-cache with broader material indexing."""
import argparse
from pathlib import Path
import shutil
import re
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"hot.hpp",p.parent/"v66_hot.hpp")
    edit(p,'#include "v57_blocks.hpp"','#include "v57_blocks.hpp"\n#include "v66_hot.hpp"')
    edit(p,'''    struct HotDescriptor { DescriptorKey key{}; CachedDescriptor* value = nullptr; };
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
    }''','''    work::HotMaterialSets<DescriptorKey,CachedDescriptor> hotDescriptors;
    void forgetHotDescriptor(const DescriptorKey& key) {
        hotDescriptors.forget(key);
    }''')
    edit(p,'''    auto& hot = hotDescriptor(key);
    CachedDescriptor* entryHit = hot.value && hot.key == key ? hot.value : nullptr;
    if (!entryHit) {
        auto found = textureDescriptors.find(key);
        if (found != textureDescriptors.end()) entryHit = &found->second;
    }
    if (entryHit) {
        entryHit->serial = counters.frames + 1;
        descriptor = entryHit->set;
        hot = {key, entryHit};
        ++counters.descriptorHits;''','''    auto& hot = hotDescriptors.bucket(key);
    CachedDescriptor* entryHit = hot.find(key);
    if (!entryHit) {
        auto found = textureDescriptors.find(key);
        if (found != textureDescriptors.end()) {
            entryHit = &found->second;
            hot.remember(key,entryHit);
        }
    }
    if (entryHit) {
        entryHit->serial = counters.frames + 1;
        descriptor = entryHit->set;
        ++counters.descriptorHits;''')
    edit(p,'''        hot = {key, entryHit};
        counters.descriptorWrites += count;''','''        hot.remember(key,entryHit);
        counters.descriptorWrites += count;''')
    # Non-owning cache entries must be invalidated at every map removal.
    s=p.read_text()
    removals=re.findall(r"\btextureDescriptors\s*\.\s*(erase|clear|extract|swap)\s*\(",s)
    if removals!=["erase","erase"]:
        raise RuntimeError(f"V66 unexpected descriptor removal paths: {removals}")
    if s.count("forgetHotDescriptor(key);")!=2:
        raise RuntimeError("V66 missing descriptor invalidation")
    edit(root/"bridge.cpp","Mafia2 Vulkan V65 ExactSubcopy","Mafia2 Vulkan V66 MaterialCache",2)
    print("V66: two-way exact texture descriptor hot-cache, full key verification and existing lifetime invalidation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
