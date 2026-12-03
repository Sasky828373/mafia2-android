#!/usr/bin/env python3
"""V47 exact frame-local uniform descriptor lookup acceleration."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(path,old,new,n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"hot_uniform.hpp",p.parent/"v47_hot_uniform.hpp")
    edit(p,'#include "v43_shader_cache.hpp"','#include "v43_shader_cache.hpp"\n#include "v47_hot_uniform.hpp"')
    edit(p,'''    std::unordered_map<Key<4>, CachedDescriptor, KeyHash> uniformDescriptors;''',
         '''    std::unordered_map<Key<4>, CachedDescriptor, KeyHash> uniformDescriptors;
    work::HotUniformSets<VkDescriptorSet> hotUniformSets;''')
    edit(p,'''void Renderer::Impl::releaseUploadPage(Frame& frame, std::uint32_t index) {
    for (auto it = frame.uniformDescriptors.begin();''',
         '''void Renderer::Impl::releaseUploadPage(Frame& frame, std::uint32_t index) {
    frame.hotUniformSets.forgetPage(index);
    for (auto it = frame.uniformDescriptors.begin();''')
    edit(p,'''    } else if (const auto found = frame.uniformDescriptors.find(key); found != frame.uniformDescriptors.end()) {
        set = found->second.set;
        ++counters.descriptorHits;''',
         '''    } else if (const auto hot = frame.hotUniformSets.find(key); hot) {
        set = hot;
        ++counters.descriptorHits;
    } else if (const auto found = frame.uniformDescriptors.find(key); found != frame.uniformDescriptors.end()) {
        set = found->second.set;
        frame.hotUniformSets.remember(key, set);
        ++counters.descriptorHits;''')
    edit(p,'''        UpdateDescriptorSets(device, writes.size(), writes.data(), 0, nullptr);
        counters.descriptorWrites += writes.size();
    }
    if (bound != set || frame.boundUniforms[0].offset''',
         '''        UpdateDescriptorSets(device, writes.size(), writes.data(), 0, nullptr);
        frame.hotUniformSets.remember(key, set);
        counters.descriptorWrites += writes.size();
    }
    if (bound != set || frame.boundUniforms[0].offset''')
    # Guard all other map-removal paths. The original source removes
    # entries only through releaseUploadPage. Future changes that introduce
    # clear/erase must explicitly invalidate the non-owning cache.
    s=p.read_text()
    import re
    removals=re.findall(r"\buniformDescriptors\s*\.\s*(erase|clear|extract|swap)\s*\(",s)
    if removals!=["erase"]:
        raise RuntimeError(f"V47: unexpected descriptor removal paths: {removals}")
    edit(root/"bridge.cpp","Mafia2 Vulkan V46 NativeHeap","Mafia2 Vulkan V47 NativeBindings",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
