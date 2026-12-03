#!/usr/bin/env python3
"""V97: event-driven alertable waits and bounded large uncached geometry shadows."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V97: expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def host(root):
    p=root/"src/native/kernel32.cpp"
    s=p.read_text()
    s=edit(s,'#include "win.h"','#include "win.h"\n#include "v97_work.hpp"')
    declaration="std::map<uint32_t, std::vector<std::pair<uint32_t, uint32_t>>> g_apcs;  // guest thread id -> (fn, data); g_kernel_mutex"
    s=edit(s,declaration,"")
    s=edit(s,"constexpr uint32_t kWaitIoCompletion = 0xc0;","")
    s=edit(s,"uint32_t CurrentTid() { return CurrentThread()->id; }",
           """uint32_t CurrentTid() { return CurrentThread()->id; }
"""+declaration+"""
m2v97::TargetWake g_apcWake;
constexpr uint32_t kWaitIoCompletion = 0xc0;
bool RunApcs();
bool HasApcLocked(uint32_t tid) {
    auto it=g_apcs.find(tid);
    return it!=g_apcs.end() && !it->second.empty();
}
bool EventApcWait() {
    static const bool enabled=SettingInt("event_apc_wait",1)!=0;
    return enabled;
}""")
    s=edit(s,"bool WaitKernel(std::unique_lock<std::mutex>& lock, uint32_t ms, KObject* const* objs, size_t n, Pred pred) {",
           "bool WaitKernel(std::unique_lock<std::mutex>& lock, uint32_t ms, KObject* const* objs, size_t n, Pred pred, uint32_t apcTid=0) {")
    s=edit(s,"    thread_local KWaiter self;\n    for (size_t i = 0; i < n; ++i)",
           "    thread_local KWaiter self;\n    m2v97::TargetWake::Registration apcRegistration(g_apcWake,apcTid,self.cv);\n    for (size_t i = 0; i < n; ++i)")
    s=edit(s,"uint32_t WaitMultiple(uint32_t n, uint32_t handles, bool all, uint32_t ms) {",
           "uint32_t WaitMultiple(uint32_t n, uint32_t handles, bool all, uint32_t ms, bool alertable=false) {")
    s=edit(s,"    WaitKernel(lock, ms, objs, n, [&] {\n        if (all) {",
           """    WaitKernel(lock, ms, objs, n, [&] {
        if (alertable && HasApcLocked(tid)) { which=kWaitIoCompletion; return true; }
        if (all) {""")
    s=edit(s,"""        return false;
    });
    return which;
}
K(WaitForMultipleObjects)""","""        return false;
    },alertable?tid:0);
    if(which==kWaitIoCompletion && alertable) {
        lock.unlock();
        RunApcs();
    }
    return which;
}
K(WaitForMultipleObjects)""")
    s=edit(s,"""    uint32_t r = AlertableWait(ms, [](uint32_t slice) {
        std::this_thread::sleep_for(std::chrono::milliseconds(slice ? slice : 1));
        return 0x102u;
    });""","""    uint32_t r;
    if(EventApcWait()) {
        const auto tid=CurrentTid();
        std::unique_lock<std::mutex> lock(g_kernel_mutex);
        const bool ready=g_apcWake.wait(lock,tid,ms,[&]{return HasApcLocked(tid);});
        lock.unlock();
        if(!ready && !ms)std::this_thread::yield();
        r=ready && RunApcs()?kWaitIoCompletion:0;
    } else r = AlertableWait(ms, [](uint32_t slice) {
        std::this_thread::sleep_for(std::chrono::milliseconds(slice ? slice : 1));
        return 0x102u;
    });""")
    s=edit(s,"    g_apcs[tid].push_back({fn, data});","    g_apcs[tid].push_back({fn, data});\n    g_apcWake.notify(tid);")
    s=edit(s,"    Return(c, AlertableWait(ms, [&](uint32_t slice) { return WaitMultiple(n, handles, all, slice); }), 5);",
           """    if(EventApcWait()) {
        Return(c,WaitMultiple(n,handles,all,ms,true),5);
        return;
    }
    Return(c, AlertableWait(ms, [&](uint32_t slice) { return WaitMultiple(n, handles, all, slice); }), 5);""")
    shutil.copyfile(HERE/"work.hpp",p.parent/"v97_work.hpp")
    p.write_text(s)
    print("V97 host: targeted APC wakeups, no 10-ms poll in alertable wait mode")
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    s=edit(s,'#include "v89_shadow_budget.hpp"','#include "v89_shadow_budget.hpp"\n#include "v97_work.hpp"')
    s=edit(s,"    std::size_t geometryShadowBytes = 0, smallGeometryShadowBytes = 0;",
           "    std::size_t geometryShadowBytes = 0, smallGeometryShadowBytes = 0, largeGeometryShadowBytes = 0;")
    s=edit(s,"    geometryShadowBytes -= versions.cpuShadow.size();",
           """    if (versions.cpuShadow.size() > m2v97::MiB)
        largeGeometryShadowBytes -= versions.cpuShadow.size();
    geometryShadowBytes -= versions.cpuShadow.size();""")
    s=edit(s,"""    if (!vk.geometryPages[slice->page].buffer.hostCached &&
        m2v89::eligible(data.size,vk.geometryShadowBytes,vk.smallGeometryShadowBytes,
                        vk.options.smallGeometryShadows)) {""",
           """    if (!vk.geometryPages[slice->page].buffer.hostCached &&
        (m2v89::eligible(data.size,vk.geometryShadowBytes,vk.smallGeometryShadowBytes,
                        vk.options.smallGeometryShadows) ||
         m2v97::largeShadow(vk.options.largeSparseGeometry && !vk.options.graphicsReference,
                            dynamic,data.size,vk.geometryShadowBytes,vk.largeGeometryShadowBytes))) {""")
    s=edit(s,"            if (shadow.size() < 4096) vk.smallGeometryShadowBytes += shadow.size();",
           """            if (shadow.size() < 4096) vk.smallGeometryShadowBytes += shadow.size();
            if (shadow.size() > m2v97::MiB) vk.largeGeometryShadowBytes += shadow.size();""")
    shutil.copyfile(HERE/"work.hpp",p.parent/"v97_work.hpp")
    p.write_text(s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V96 ArenaUniforms","Mafia2 Vulkan V97 EventGeometry",2))
    print("V97 renderer: opt-in 1-4 MiB dynamic shadows within existing 32 MiB budget")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
