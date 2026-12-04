#!/usr/bin/env python3
"""V120: remove diagnostic polling from the production import dispatcher."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V120 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def imports(s):
    old='''    int slow = g_import_slow.load(std::memory_order_relaxed);
    if (__builtin_expect(slow < 0, 0)) {
        slow = ((m2v117::quiet ? nullptr : getenv("MAFIA2RE_TRACE_IMPORTS")) || ImportProfiling()) ? 1 : 0;
        g_import_slow.store(slow, std::memory_order_relaxed);
    }
    if (__builtin_expect(!slow && !m2v104::traceActive(g_trace_until_ns,[]{
            return uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
        }), 1)) {'''
    new='''    const int slow = m2v120::diagnosticMode<m2v117::quiet>([]{
        int mode = g_import_slow.load(std::memory_order_relaxed);
        if (__builtin_expect(mode < 0, 0)) {
            mode = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
            g_import_slow.store(mode, std::memory_order_relaxed);
        }
        return mode;
    });
    if (__builtin_expect(m2v120::fastAllowed<m2v117::quiet>(slow,[]{
            return m2v104::traceActive(g_trace_until_ns,[]{
                return uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
            });
        }), 1)) {'''
    s=edit(s,old,new)
    # A missing fast entry retains the original locked lookup, alignment,
    # bounds, publication and fatal handling. Skip even cold trace reads
    # only in the explicitly quiet production build.
    s=edit(s,'''if (uint64_t until = g_trace_until_ns.load(std::memory_order_relaxed);''',
           '''if (uint64_t until = m2v117::quiet ? 0 : g_trace_until_ns.load(std::memory_order_relaxed);''')
    return s
def host(root):
    p=root/"src/native/imports.cpp"
    s=imports(p.read_text())
    shutil.copyfile(HERE/"dispatch.hpp",p.parent/"v120_dispatch.hpp")
    p.write_text('#include "v120_dispatch.hpp"\n'+s)
    print("V120 host: compile out diagnostic mode and trace-deadline reads on the Android import fast path")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V119 StateWork","Mafia2 Vulkan V120 QuietDispatch",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
