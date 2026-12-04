#!/usr/bin/env python3
"""V112: move immutable shader-key hashing out of the cache lock."""
import argparse
from pathlib import Path

def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V112 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))

def renderer(root):
    p=root/"src/v43_shader_cache.hpp"
    edit(p,'''        std::lock_guard<std::mutex> lock(mutex);
        load();
        const auto range=records.equal_range(hash(input,n));''','''        const auto key=hash(input,n);
        std::lock_guard<std::mutex> lock(mutex);
        load();
        const auto range=records.equal_range(key);''')
    edit(p,'''        std::lock_guard<std::mutex> lock(mutex);
        load();
        const auto key=hash(input,n);''','''        const auto key=hash(input,n);
        std::lock_guard<std::mutex> lock(mutex);
        load();''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V111 PathAudit","Mafia2 Vulkan V112 WorkAudit",2)
    print("V112: shader key hashing outside shared lock; unchanged exact cache identity")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
