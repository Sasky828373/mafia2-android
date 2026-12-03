#!/usr/bin/env python3
"""V95: stable host table chunk locality and two exact recent pipeline selections."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/d3d9.cpp"
    s=p.read_text()
    block=s[s.index("class HostTable {"):s.index("HostTable g_hosts;")]
    writes=re.findall(r"\bchunks_\s*\[[^\]\n]+\]\s*\.\s*(store|exchange|compare_exchange_weak|compare_exchange_strong)\s*\(",block)
    if writes!=["store"] or "delete" in block or "free(" in block or "~HostTable" in block:
        raise RuntimeError("V95: host chunk lifetime audit failed")
    if len(re.findall(r"\bHostTable\s+\w+\s*[;{]",s))!=1:
        raise RuntimeError("V95: expected single permanent host table")
    shutil.copyfile(HERE/"lookup.hpp",p.parent/"v95_lookup.hpp")
    edit(p,'#include "v91_query_guard.hpp"','#include "v91_query_guard.hpp"\n#include "v95_lookup.hpp"')
    edit(p,'''    void* Get(uint32_t i) const {
        return chunks_[i >> kBits].load(std::memory_order_acquire)[i & kMask].load(std::memory_order_acquire);
    }''','''    void* Get(uint32_t i) const {
        return chunkFor(i)[i & kMask].load(std::memory_order_acquire);
    }''')
    edit(p,'''        auto* chunk = chunks_[i >> kBits].load(std::memory_order_acquire);
        if (!chunk) return false;''','''        auto* chunk = chunkFor(i);
        if (!chunk) return false;''')
    edit(p,'''    std::atomic<std::atomic<void*>*> chunks_[kChunks] = {};''','''    std::atomic<void*>* chunkFor(uint32_t i) const {
        static thread_local m2v95::StableChunkCache<std::atomic<void*>> cache;
        return cache.get(this,i >> kBits,[&](uint32_t chunk) {
            return chunks_[chunk].load(std::memory_order_acquire);
        });
    }
    std::atomic<std::atomic<void*>*> chunks_[kChunks] = {};''')
    print("V95 host: exact stable chunk locality, every mutable slot still atomically loaded")
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    if re.search(r"\bpipelines\s*\.\s*(erase|clear|extract|swap)\s*\(",s):
        print("V95 renderer: pipeline lifetime audit declined; existing V23 cache retained")
    else:
        shutil.copyfile(HERE/"lookup.hpp",p.parent/"v95_lookup.hpp")
        edit(p,'#include "v94_work.hpp"','#include "v94_work.hpp"\n#include "v95_lookup.hpp"')
        edit(p,'''    PipelineKey recentPipelineKey{};
    PipelineBinding recentPipeline{};''','''    m2v95::PipelinePair<PipelineKey,PipelineBinding> recentPipelines;''')
        edit(p,'''    if (program.recentPipeline.handle && program.recentPipelineKey == key)
        return program.recentPipeline;''','''    if (const auto* recent=program.recentPipelines.find(key))
        return *recent;''')
        edit(p,'''        program.recentPipelineKey = key;
        program.recentPipeline = existing->second;''','''        program.recentPipelines.remember(key,existing->second);''')
        edit(p,'''    program.recentPipelineKey = key;
    program.recentPipeline = entry->second;''','''    program.recentPipelines.remember(key,entry->second);''')
        if re.search(r"\brecentPipeline(?:Key)?\b",p.read_text()):
            raise RuntimeError("V95: unhandled original pipeline cache references")
    edit(root/"bridge.cpp","Mafia2 Vulkan V94 QueueMemory","Mafia2 Vulkan V95 NativeLookup",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
