#!/usr/bin/env python3
"""V96: indexed guest free ranges and bulk exact uniform validation."""
import argparse
from pathlib import Path
import shutil
import re
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V96: expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def host(root):
    p=root/"src/native/memory.cpp"
    s=p.read_text()
    # All mutations are confined to the known first-fit arena implementation.
    if len(re.findall(r"\bg_free\s*\[",s))!=5 or len(re.findall(r"\bg_free\.erase\s*\(",s))!=3:
        raise RuntimeError("V96 unexpected free-map mutation")
    if re.search(r"\bg_free\.(clear|insert|emplace|extract|swap|merge|try_emplace)\s*\(",s):
        raise RuntimeError("V96 unexpected free-map API")
    s=edit(s,'#include "v46_work.hpp"','#include "v46_work.hpp"\n#include "v96_work.hpp"')
    s=edit(s,'std::map<uint32_t, uint32_t> g_free;  // start -> size, page ranges available',
        '''std::map<uint32_t, uint32_t> g_free;  // start -> size, page ranges available
m2v96::FreeIndex g_free_index;
void SetFreeRange(uint32_t addr,uint32_t bytes) {
    g_free[addr]=bytes;
    g_free_index.set(addr,bytes);
}
void EraseFreeRange(std::map<uint32_t,uint32_t>::iterator it) {
    g_free_index.set(it->first,0);
    g_free.erase(it);
}''')
    s=edit(s,'''        g_free.erase(f);
        if (at > fs) {
            g_free[fs] = at - fs;
        }
        if (at + size < fs + fsz) {
            g_free[at + size] = fs + fsz - (at + size);
        }''','''        EraseFreeRange(f);
        if (at > fs) {
            SetFreeRange(fs,at-fs);
        }
        if (at + size < fs + fsz) {
            SetFreeRange(at+size,fs+fsz-(at+size));
        }''')
    s=edit(s,'''    for (auto f = g_free.begin(); f != g_free.end(); ++f) {
        if (f->second < size) continue;
        uint32_t a = f->first, rest = f->second - size;
        if (!MapGuest(a, size)) return 0;
        g_free.erase(f);
        if (rest) {
            g_free[a + size] = rest;
        }
        g_used[a] = size;
        return a;
    }''','''    // Build the index only once fragmentation makes a linear search costly.
    if (g_free.size() >= 64 && !g_free_index.active()) g_free_index.activate(g_free);
    auto first = g_free_index.active() ? g_free.find(g_free_index.first(size)) : g_free.begin();
    for (auto f = first; f != g_free.end(); ++f) {
        if (f->second < size) continue;
        uint32_t a = f->first, rest = f->second - size;
        if (!MapGuest(a, size)) return 0;
        if (rest) {
            // Reuse the map node; no allocation needed for the remainder.
            auto node=g_free.extract(f);
            g_free_index.set(a,0);
            node.key()=a+size;
            node.mapped()=rest;
            g_free.insert(std::move(node));
            g_free_index.set(a+size,rest);
        } else EraseFreeRange(f);
        g_used[a] = size;
        return a;
    }''')
    s=edit(s,"    g_free[kArenaLo] = kArenaHi - kArenaLo;","    SetFreeRange(kArenaLo,kArenaHi-kArenaLo);")
    s=edit(s,"        g_free.erase(next);","        EraseFreeRange(next);")
    s=edit(s,"            prev->second += size;","            prev->second += size;\n            g_free_index.set(prev->first,prev->second);")
    s=edit(s,"    g_free[a] = size;","    SetFreeRange(a,size);")
    if len(re.findall(r"\bg_free\s*\[",s))!=1 or len(re.findall(r"\bg_free\.erase\s*\(",s))!=1:
        raise RuntimeError("V96 free-range audit incomplete")
    shutil.copyfile(HERE/"work.hpp",p.parent/"v96_work.hpp")
    p.write_text(s)
    print("V96 host: exact first-fit index, lazy activation and map node reuse")
def renderer(root):
    p=root/"src/shader.cpp"
    s=p.read_text()
    # No changes to shader values or matching of present registers.
    s=edit(s,'''            constexpr std::uint8_t zero[16] = {};
            for (std::size_t j = available; j < uniform.count; ++j)
                if (std::memcmp(dst + j * 16, zero, 16)) return false;''','''            if (!m2v96::zeroRegisters(dst+available*16,uniform.count-available)) return false;''')
    shutil.copyfile(HERE/"work.hpp",p.parent/"v96_work.hpp")
    p.write_text('#include "v96_work.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V95 NativeLookup","Mafia2 Vulkan V96 ArenaUniforms",2))
    print("V96 renderer: exact bulk validation of missing uniform registers")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
