#!/usr/bin/env python3
"""V109: synchronized, prefix-only delayed geometry retirement."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V109 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/d3d9.cpp"
    shutil.copyfile(HERE/"retirement.hpp",p.parent/"v109_retirement.hpp")
    edit(p,'#include "v105_query.hpp"','#include "v105_query.hpp"\n#include "v109_retirement.hpp"\n#include <deque>')
    edit(p,'''std::vector<Grave> g_graves;
uint32_t g_present_count = 0;''','''std::deque<Grave> g_graves;
std::atomic<bool> g_graves_pending{false};
std::atomic<uint32_t> g_present_count{0};''')
    edit(p,'''    size_t kept = 0;
    for (const Grave& gr : g_graves) {
        if (!all && g_present_count - gr.frame < kGraveFrames) {
            g_graves[kept++] = gr;
            continue;
        }''','''    const auto now=g_present_count.load(std::memory_order_relaxed);
    const auto count=m2v109::readyPrefix(g_graves,now,kGraveFrames,all);
    for (std::size_t i=0;i<count;++i) {
        const Grave gr=g_graves[i];''')
    edit(p,'''    g_graves.resize(kept);''','''    for(std::size_t i=0;i<count;++i) g_graves.pop_front();
    g_graves_pending.store(!g_graves.empty(),std::memory_order_release);''')
    edit(p,'''            g_graves.push_back({g, host, g_present_count});''','''            g_graves.push_back({g, host, g_present_count.load(std::memory_order_relaxed)});
            g_graves_pending.store(true,std::memory_order_release);''')
    edit(p,'''    ++g_present_count;''','''    g_present_count.fetch_add(1,std::memory_order_relaxed);''')
    edit(p,'''    if (!g_graves.empty()) DrainGraves(false);''','''    if (g_graves_pending.load(std::memory_order_acquire)) DrainGraves(false);''')
    print("V109: atomic frame counter and pending flag; exact ordered retirement prefix")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V108 RenderSubmit","Mafia2 Vulkan V109 NativeRetirement",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
