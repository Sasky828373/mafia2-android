#!/usr/bin/env python3
"""V71 avoid duplicate descriptor probes and count real optimization selections."""
import argparse
from pathlib import Path
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    std::uint64_t partialMipBytesSaved = 0;",
         """    std::uint64_t partialMipBytesSaved = 0;
    std::uint64_t materialHotHits = 0, materialMapHits = 0, materialMapMisses = 0;
    std::uint64_t uniformHotHits = 0, containedCopySkips = 0;""")
    p=root/"src/renderer.cpp"
    edit(p,'''    auto& hot = hotDescriptors.bucket(key);
    CachedDescriptor* entryHit = hot.find(key);
    if (!entryHit) {
        auto found = textureDescriptors.find(key);
        if (found != textureDescriptors.end()) {
            entryHit = &found->second;
            hot.remember(key,entryHit);
        }
    }''','''    auto* hot = options.graphicsReference ? nullptr : &hotDescriptors.bucket(key);
    CachedDescriptor* entryHit = hot ? hot->find(key) : nullptr;
    if (entryHit) ++counters.materialHotHits;
    else {
        auto found = textureDescriptors.find(key);
        if (found != textureDescriptors.end()) {
            entryHit = &found->second;
            if (hot) hot->rememberMissing(key,entryHit);
            ++counters.materialMapHits;
        } else ++counters.materialMapMisses;
    }''')
    edit(p,'''        hot.remember(key,entryHit);
        counters.descriptorWrites += count;''','''        if (hot) hot->rememberMissing(key,entryHit);
        counters.descriptorWrites += count;''')
    edit(p,'''    } else if (const auto hot = options.graphicsReference ? VkDescriptorSet{} : frame.hotUniformSets.find(key); hot) {
        set = hot;
        ++counters.descriptorHits;''','''    } else if (const auto hot = options.graphicsReference ? VkDescriptorSet{} : frame.hotUniformSets.find(key); hot) {
        set = hot;
        ++counters.uniformHotHits;
        ++counters.descriptorHits;''')
    edit(p,'''            if (exact || contained) {
                ++vk.counters.repeatedImageCopiesSkipped;''','''            if (exact || contained) {
                if (!exact && contained) ++vk.counters.containedCopySkips;
                ++vk.counters.repeatedImageCopiesSkipped;''')
    p=root/"bridge.cpp"
    edit(p,'''            logError("V70MipWork", line);''','''            logError("V70MipWork", line);
            std::snprintf(line, sizeof(line),
                "frame=%llu material_hot_hits=%llu material_map_hits=%llu material_map_misses=%llu uniform_hot_hits=%llu contained_copy_skips=%llu",
                asUll(stats.frames),asUll(stats.materialHotHits-prev.materialHotHits),
                asUll(stats.materialMapHits-prev.materialMapHits),asUll(stats.materialMapMisses-prev.materialMapMisses),
                asUll(stats.uniformHotHits-prev.uniformHotHits),asUll(stats.containedCopySkips-prev.containedCopySkips));
            logError("V71BindingWork", line);''')
    edit(p,"Mafia2 Vulkan V70 ActiveMips","Mafia2 Vulkan V71 MeasuredBindings",2)
    p=root/"tests/smoke.cpp"
    edit(p,'''        require(renderer.stats().repeatedImageCopiesSkipped-start==(enabled?1u:0u),"V65 contained copy");''','''        require(renderer.stats().repeatedImageCopiesSkipped-start==(enabled?1u:0u),"V65 contained copy");
        require(renderer.stats().containedCopySkips==(enabled?1u:0u),"V71 exact contained copy counter");''')
    print("V71: avoid duplicate material lookup, conservative map-only reference, precise selection counters")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
