#!/usr/bin/env python3
"""V98: avoid repeated immutable native lookup misses and redundant notifications."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V98: expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def host(root):
    p=root/"src/native/runtime.cpp"
    s=p.read_text()
    start=s.index('extern "C" RecompFn RecompLookup(uint32_t target) {')
    end=s.index("\n// Thunks are not recompiled",start)
    fn=s[start:end]
    # Only cache definitive absence from the immutable, built native table.
    # Do NOT cache results of FollowThunks, DispatchImport, IAT loads or ICs.
    fn=edit(fn,"    if (g_compact_hash) {","    static thread_local m2v98::MissCache misses;\n    if (misses.contains(target)) return nullptr;\n    if (g_compact_hash) {")
    fn=edit(fn,"            if (!entry) return nullptr;","            if (!entry) { misses.remember(target); return nullptr; }")
    fn=edit(fn,"        if (!g_hash[h].va) return nullptr;","        if (!g_hash[h].va) { misses.remember(target); return nullptr; }")
    s=s[:start]+fn+s[end:]
    s=edit(s,'#include "guest.h"','#include "guest.h"\n#include "v98_work.hpp"')
    # Table construction is once-only, and the cache follows the positive
    # lookup path. Existing exact keys and import fallbacks are retained.
    p.write_text(s)
    p=root/"src/native/win.h"
    s=p.read_text()
    s=edit(s,"struct KWaiter {\n    std::condition_variable cv;\n};","struct KWaiter {\n    std::condition_variable cv;\n    m2v98::WakeGate wake;\n};")
    s=edit(s,"        for (KWaiter* w : waiters) w->cv.notify_one();",
           "        for (KWaiter* w : waiters) w->wake.signal([&]{w->cv.notify_one();});")
    # Include outside namespace.
    pos=s.index("namespace native {")
    s=s[:pos]+'#include "v98_work.hpp"\n\n'+s[pos:]
    p.write_text(s)
    p=root/"src/native/kernel32.cpp"
    s=p.read_text()
    s=edit(s,"    thread_local KWaiter self;\n    m2v97::TargetWake::Registration",
           "    thread_local KWaiter self;\n    self.wake.recheck();\n    const auto checked=[&]{self.wake.recheck();return pred();};\n    m2v97::TargetWake::Registration")
    s=edit(s,"        self.cv.wait(lock, pred);","        self.cv.wait(lock, checked);")
    s=edit(s,"        ok = self.cv.wait_for(lock, std::chrono::milliseconds(ms), pred);",
           "        ok = self.cv.wait_for(lock, std::chrono::milliseconds(ms), checked);")
    s=edit(s,"    return ok;\n}\n\n// ---- files ----","    self.wake.recheck();\n    return ok;\n}\n\n// ---- files ----")
    p.write_text(s)
    shutil.copyfile(HERE/"work.hpp",root/"src/native/v98_work.hpp")
    print("V98 host: exact negative native dispatch cache and coalesced wake requests")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V97 EventGeometry","Mafia2 Vulkan V98 CPUExtreme",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
