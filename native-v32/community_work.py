#!/usr/bin/env python3
"""V32: bounded hot synchronization caches and partial geometry rotation."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/kernel32.cpp"
    edit(p,"#include <algorithm>","#include <algorithm>\n#include <array>")
    # Preserve the lowest free handle semantics while avoiding a scan of
    # every occupied slot on each resource creation.
    edit(p,'''uint32_t g_handles_used = 0;  // slots below this have been handed out at least once''',
           '''uint32_t g_handles_used = 0;  // slots below this have been handed out at least once
uint32_t g_first_free_handle = 0;  // guarded by g_handles_mutex''')
    edit(p,'''    uint32_t i = 0;
    while (i < g_handles_used && g_handles[i].load(std::memory_order_relaxed)) ++i;''',
           '''    uint32_t i = g_first_free_handle;
    while (i < g_handles_used && g_handles[i].load(std::memory_order_relaxed)) ++i;''')
    edit(p,'''    g_handles[i].store(obj, std::memory_order_release);
    return 0x100 + 4 * i;''',
           '''    g_handles[i].store(obj, std::memory_order_release);
    g_first_free_handle = i + 1;
    return 0x100 + 4 * i;''')
    edit(p,'''        obj = g_handles[i].exchange(nullptr);''',
           '''        obj = g_handles[i].exchange(nullptr);
        if (obj) g_first_free_handle = std::min(g_first_free_handle, i);''')
    # Critical-section addresses map to permanent host mutexes. Exact
    # tagged hits bypass a hash lookup and never change mutex behavior.
    edit(p,'''    thread_local std::unordered_map<uint32_t, std::recursive_mutex*> cache;
    auto& m = cache[cs];
    if (!m) m = CriticalSectionSlow(cs);
    return m;''',
           '''    struct Entry { uint32_t address = 0; std::recursive_mutex* mutex = nullptr; };
    thread_local std::array<Entry, 128> hot{};
    auto& entry = hot[((cs * 2654435761u) >> 25)];
    if (entry.mutex && entry.address == cs) return entry.mutex;
    thread_local std::unordered_map<uint32_t, std::recursive_mutex*> cache;
    auto& m = cache[cs];
    if (!m) m = CriticalSectionSlow(cs);
    entry = {cs, m};
    return m;''')
    # The Win32 legal maximum is 64 wait handles. Keep a fallback for
    # nonstandard inputs so the existing behavior is not tightened.
    edit(p,'''    std::vector<KObject*> objs;
    for (uint32_t i = 0; i < n; ++i) objs.push_back(HandleObject(R32(handles + 4 * i)));''',
           '''    std::array<KObject*, 64> local;
    std::vector<KObject*> overflow;
    if (n > local.size()) overflow.resize(n);
    auto* objs = n <= local.size() ? local.data() : overflow.data();
    for (uint32_t i = 0; i < n; ++i) objs[i] = HandleObject(R32(handles + 4 * i));''')
    edit(p,'''    WaitKernel(lock, ms, objs.data(), objs.size(), [&] {
        if (all) {
            for (KObject* o : objs)
                if (!o || !o->Signaled(tid)) return false;
            for (KObject* o : objs) o->Acquire(tid);''',
           '''    WaitKernel(lock, ms, objs, n, [&] {
        if (all) {
            for (uint32_t i = 0; i < n; ++i)
                if (!objs[i] || !objs[i]->Signaled(tid)) return false;
            for (uint32_t i = 0; i < n; ++i) objs[i]->Acquire(tid);''')
    edit(p,'''        for (uint32_t i = 0; i < objs.size(); ++i) {''',
           '''        for (uint32_t i = 0; i < n; ++i) {''')
    # Avoid a startup spin while the child thread creates its guest state.
    # Publish under the existing kernel lock; the creator sleeps until
    # the exact ID is ready. Thread start/suspend semantics are unchanged.
    edit(p,'''    std::atomic<uint32_t> id{0};
    std::thread([t, stack, start, param, &id]() {''',
           '''    uint32_t id = 0;
    std::condition_variable started;
    std::thread([t, stack, start, param, &id, &started]() {''')
    edit(p,'''        id.store(g->id);
        {
            std::unique_lock<std::mutex> lock(g_kernel_mutex);
            g_kernel_cv.wait(lock, [t] { return !t->suspended; });''',
           '''        {
            std::unique_lock<std::mutex> lock(g_kernel_mutex);
            id = g->id;
            started.notify_one();
            g_kernel_cv.wait(lock, [t] { return !t->suspended; });''')
    edit(p,'''    while (!id.load()) std::this_thread::yield();
    if (tid_out) W32(tid_out, id.load());''',
           '''    {
        std::unique_lock<std::mutex> lock(g_kernel_mutex);
        started.wait(lock, [&] { return id != 0; });
    }
    if (tid_out) W32(tid_out, id);''')
    print("V32 host: exact hot mutex cache, lowest free handle cursor, allocation-free common waits, no startup spin")

def renderer(root):
    root=Path(root); p=root/"src/renderer.cpp"
    # Dynamic buffers can also benefit from an idle spare when updates
    # touch only a small fraction of a buffer. Use the existing global
    # spare budget, retirement and dirty-range tracking without changing
    # data or synchronizing against the GPU.
    edit(p,'''        if (empty && !dynamic && bytes <= GeometrySpareBudget - vk.geometrySpareBytes) {''',
           '''        const bool usefulDynamicSpare = dynamic && data.size >= 4096 &&
            data.size <= 1024 * 1024 && edits->bytes() <= data.size / 4;
        if (empty && (!dynamic || usefulDynamicSpare) &&
            bytes <= GeometrySpareBudget - vk.geometrySpareBytes) {''')
    # Use the existing CPU shadow to detect more partially changed large
    # ranges without reading write-combined GPU memory. Keep the existing
    # bounded dense-update fast path.
    edit(p,'''                    if (!std::memcmp(old + first, incoming + first, 256) ||
                        !std::memcmp(old + end - 256, incoming + end - 256, 256)) {''',
           '''                    const auto middle = first + (end - first) / 2;
                    if (!std::memcmp(old + first, incoming + first, 256) ||
                        !std::memcmp(old + middle, incoming + middle, 256) ||
                        !std::memcmp(old + end - 256, incoming + end - 256, 256)) {''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V31 ThermalUBWC","Mafia2 Vulkan V32 CommunityWork",2)
    print("V32 renderer: bounded dynamic buffer reuse, exact sparse geometry detection")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: community_work.py host | renderer SOURCE_ROOT")
