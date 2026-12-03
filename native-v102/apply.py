#!/usr/bin/env python3
"""V102: exact two-way critical-section cache and single waiter removal."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V102 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize(s):
    if re.search(r"\bg_cs\s*\.\s*(erase|clear|extract|swap)\s*\(",s):
        raise RuntimeError("V102: permanent mutex lifetime audit failed")
    s=edit(s,'#include "v97_work.hpp"','#include "v97_work.hpp"\n#include "v102_work.hpp"')
    s=edit(s,'''    struct Entry { uint32_t address = 0; std::recursive_mutex* mutex = nullptr; };
    thread_local std::array<Entry, 128> hot{};
    auto& entry = hot[((cs * 2654435761u) >> 25)];
    if (entry.mutex && entry.address == cs) return entry.mutex;
    thread_local std::unordered_map<uint32_t, std::recursive_mutex*> cache;
    auto& m = cache[cs];
    if (!m) m = CriticalSectionSlow(cs);
    entry = {cs, m};
    return m;''','''    thread_local m2v102::LockCache<std::recursive_mutex> hot;
    return hot.get(cs,[](uint32_t address) {
        thread_local std::unordered_map<uint32_t, std::recursive_mutex*> cache;
        auto& m = cache[address];
        if (!m) m = CriticalSectionSlow(address);
        return m;
    });''')
    s=edit(s,'''        auto& w = objs[i]->waiters;
        for (size_t k = 0; k < w.size(); ++k) {''','''        auto& w = objs[i]->waiters;
        if (n==1 && m2v102::popLast(w,&self)) continue;
        for (size_t k = 0; k < w.size(); ++k) {''')
    return s
def host(root):
    p=root/"src/native/kernel32.cpp"
    s=optimize(p.read_text())
    shutil.copyfile(HERE/"work.hpp",p.parent/"v102_work.hpp")
    p.write_text(s)
    print("V102: two exact recent mutexes per cache set; last single waiter O(1) removal")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V101 NativeSynthCPU","Mafia2 Vulkan V102 JobSystemCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
