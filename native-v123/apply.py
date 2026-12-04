#!/usr/bin/env python3
"""V123: compile out guest function diagnostics and preserve crash recovery."""
import argparse
from pathlib import Path
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V123 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/runtime.cpp"
    s=p.read_text()
    # RecompTrace is a debug-only hook; no guest state is written by it.
    # In production the console that arms it is already disabled.
    # Returning before the lock also prevents a null fnlog FILE* use.
    s=edit(s,'extern "C" void RecompTrace(Ctx* c, uint32_t va) {',
           '''extern "C" void RecompTrace(Ctx* c, uint32_t va) {
    if constexpr (m2v117::quiet) { (void)c; (void)va; return; }''')
    # Guard the real file error path even for desktop diagnostics.
    s=edit(s,"    if (t.log) {","    if (t.log) {")
    s=edit(s,"        static uint64_t seq = 0;",'''        if (f) {
        static uint64_t seq = 0;''')
    s=edit(s,"        fflush(f);\n    }\n    t.last_ecx",'''        fflush(f);
        }
    }
    t.last_ecx''')
    if '#include "v117_quiet.hpp"' not in s:
        s='#include "v117_quiet.hpp"\n'+s
    p.write_text(s)
    print("V123: guest debug function trace no longer locks or reads trace map on Android; file failure safe")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V122 QuietLookup","Mafia2 Vulkan V123 QuietTrace",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
