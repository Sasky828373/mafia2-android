#!/usr/bin/env python3
"""V104: restore import fast path when debug trace expires; single range decode."""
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
    s=edit(s,'''bool InImportArea(uint32_t target) {
    const auto base = g_thunk_base.load(std::memory_order_acquire);
    return base && target - base < kThunkSize;
}

bool DispatchImport(Ctx* ctx, uint32_t target) {
    const auto base = g_thunk_base.load(std::memory_order_acquire);
    if (!base || target - base >= kThunkSize) return false;
    if (target & (kSlot - 1)) Fatal("call into the import area at %08x", target);
    const auto index = (target - base) / kSlot;''','''uint32_t ImportOffset(uint32_t target) {
    return m2v104::importOffset(g_thunk_base.load(std::memory_order_acquire),target,kThunkSize);
}
bool InImportArea(uint32_t target) {
    return ImportOffset(target)!=m2v104::invalidOffset;
}

bool DispatchImport(Ctx* ctx,uint32_t target) {
    const auto offset=ImportOffset(target);
    if(offset==m2v104::invalidOffset)return false;
    return DispatchImportAtOffset(ctx,target,offset);
}
bool DispatchImportAtOffset(Ctx* ctx,uint32_t target,uint32_t offset) {
    // Internal callers have already validated the range against the
    // permanent thunk base. Preserve the alignment and slot checks.
    if (target & (kSlot - 1)) Fatal("call into the import area at %08x", target);
    const auto index = offset / kSlot;''')
    s=edit(s,'''    if (__builtin_expect(!slow && !g_trace_until_ns.load(std::memory_order_relaxed), 1)) {''','''    if (__builtin_expect(!slow && !m2v104::traceActive(g_trace_until_ns,[]{
            return uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
        }), 1)) {''')
    return s
def optimize_runtime(s):
    s=edit(s,'''static inline void CallImport(Ctx* ctx, uint32_t target) {
    Ctx* saved = tl_ctx;
    tl_ctx = ctx;
    native::DispatchImport(ctx, target);
    tl_ctx = saved;
}''','''static inline void CallImport(Ctx* ctx, uint32_t target, uint32_t offset) {
    Ctx* saved = tl_ctx;
    tl_ctx = ctx;
    native::DispatchImportAtOffset(ctx,target,offset);
    tl_ctx = saved;
}''')
    s=edit(s,'''    if (native::InImportArea(target)) {
        CallImport(ctx, target);
        return;
    }''','''    if (const auto offset=native::ImportOffset(target); offset!=UINT32_MAX) {
        CallImport(ctx,target,offset);
        return;
    }''',2)
    return s
def host(root):
    p=root/"src/native/imports.cpp"
    imports=optimize_imports(p.read_text())
    r=root/"src/native/runtime.cpp"
    runtime=optimize_runtime(r.read_text())
    g=root/"src/native/guest.h"
    guest=edit(g.read_text(),"bool DispatchImport(Ctx* ctx, uint32_t target);",
               """bool DispatchImport(Ctx* ctx, uint32_t target);
// ImportOffset returns UINT32_MAX outside the permanent import arena.
// DispatchImportAtOffset is internal and requires an offset from ImportOffset.
uint32_t ImportOffset(uint32_t target);
bool DispatchImportAtOffset(Ctx* ctx,uint32_t target,uint32_t offset);""")
    shutil.copyfile(HERE/"work.hpp",p.parent/"v104_work.hpp")
    p.write_text(imports)
    r.write_text(runtime)
    g.write_text(guest)
    print("V104: single import classification; expired debug trace returns to lock-free normal path")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V103 StreamingCPU","Mafia2 Vulkan V104 DispatchCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
