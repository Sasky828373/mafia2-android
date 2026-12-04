#!/usr/bin/env python3
"""V104: restore import fast path when debug trace expires."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V104 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize_imports(s):
    s=edit(s,'#include "guest.h"','#include "guest.h"\n#include "v104_work.hpp"')
    s=edit(s,'''    if (__builtin_expect(!slow && !g_trace_until_ns.load(std::memory_order_relaxed), 1)) {''','''    if (__builtin_expect(!slow && !m2v104::traceActive(g_trace_until_ns,[]{
            return uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
        }), 1)) {''')
    return s
def host(root):
    p=root/"src/native/imports.cpp"
    imports=optimize_imports(p.read_text())
    shutil.copyfile(HERE/"work.hpp",p.parent/"v104_work.hpp")
    p.write_text(imports)
    print("V104: expired debug trace returns to lock-free normal path")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V103 StreamingCPU","Mafia2 Vulkan V104 DispatchCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
