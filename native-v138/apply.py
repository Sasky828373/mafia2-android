#!/usr/bin/env python3
"""V138: avoid the global registry mutex on repeated immutable fiber lookups."""
import argparse
import re
import shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError(f"V138 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/thread.cpp"
    s=p.read_text()
    # Existing FiberDelete is intentionally a no-op for lifetime. Do
    # not cache mutable guest handles or pointers to reclaimed objects.
    if len(re.findall(r"\bg_fibers\b",s))!=5 or re.search(r"\bdelete\s+f\b|\bfree\s*\(\s*f\s*\)",s):
        raise RuntimeError("V138 fiber lifetime changed; review cache")
    old="""Fiber* FiberOf(uint32_t handle) {
    std::lock_guard<std::mutex> lock(g_fibers_mutex);
    uint32_t index = R32(handle + 4);
    return index < g_fibers.size() ? g_fibers[index] : nullptr;
}"""
    s=edit(s,old,"""Fiber* FiberOf(uint32_t handle) {
    // Read the guest index on every lookup, just as before. Only the
    // immutable index->pointer mapping is cached per host thread.
    const uint32_t index = R32(handle + 4);
    static thread_local m2v138::StableFiberCache<Fiber> cache;
    return cache.get(index,[](uint32_t i) -> Fiber* {
        std::lock_guard<std::mutex> lock(g_fibers_mutex);
        return i < g_fibers.size() ? g_fibers[i] : nullptr;
    });
}""")
    for proof in ("g_fibers.push_back(f);", "W32(f->handle + 4, uint32_t(g_fibers.size()));",
                  "The stacks stay allocated: deleting the running fiber's stacks"):
        if proof not in s: raise RuntimeError("V138 missing lifetime proof: "+proof)
    shutil.copyfile(HERE/"fiber_cache.hpp",p.parent/"v138_fiber_cache.hpp")
    p.write_text('#include "v138_fiber_cache.hpp"\n'+s)
    print("V138 host: exact positive per-thread fiber registry cache; misses still locked")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V136 RegionUnion","Mafia2 Vulkan V138 FiberCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
