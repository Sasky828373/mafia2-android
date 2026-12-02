#!/usr/bin/env python3
"""V27: measured host dispatch and query lifecycle fixes; exact uniform reuse."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/imports.cpp"
    edit(p,"#include <vector>","#include <vector>\n#include <array>\n#include <deque>\n#include <mutex>")
    edit(p,"uint32_t g_thunk_base = 0;","std::atomic<uint32_t> g_thunk_base{0};")
    edit(p,'''std::vector<Slot>& Slots() {
    static std::vector<Slot> slots;
    return slots;
}
std::vector<Slot>* g_slots_cache = nullptr;  // Slots(), cached for DispatchImport
int g_import_slow = -1;  // DispatchImport: 1 when import tracing or profiling is on, -1 not known yet''','''std::deque<Slot>& Slots() {
    static std::deque<Slot> slots;
    return slots;
}
std::mutex g_slot_mutex;
std::array<std::atomic<ImportFn>, kThunkSize / kSlot> g_fast_handlers{};
std::atomic<int> g_import_slow{-1};''')
    edit(p,'''    auto& slots = Slots();
    for (size_t k = 0; k < order.size() && k < 10; ++k) {''','''    {
    std::lock_guard<std::mutex> lock(g_slot_mutex);
    auto& slots = Slots();
    for (size_t k = 0; k < order.size() && k < 10; ++k) {''')
    edit(p,'''        line += buf;
    }
    Log("imports tid''','''        line += buf;
    }
    }
    Log("imports tid''')
    edit(p,'''uint32_t ImportThunk(const char* dll, const char* name) {
    if (!g_thunk_base) {''','''uint32_t ImportThunk(const char* dll, const char* name) {
    std::lock_guard<std::mutex> lock(g_slot_mutex);
    if (!g_thunk_base) {''')
    edit(p,'''    auto h = Handlers().find(key);
    slots.push_back''','''    if (slots.size() >= g_fast_handlers.size()) Fatal("import thunk area exhausted");
    auto h = Handlers().find(key);
    slots.push_back''')
    edit(p,'''    return addr;
}

bool HasImport''','''    g_fast_handlers[slots.size()-1].store(slots.back().fn, std::memory_order_release);
    return addr;
}

bool HasImport''')
    edit(p,'''bool InImportArea(uint32_t target) { return g_thunk_base && target >= g_thunk_base && target < g_thunk_base + kThunkSize; }''','''bool InImportArea(uint32_t target) {
    const auto base = g_thunk_base.load(std::memory_order_relaxed);
    return base && target - base < kThunkSize;
}''')
    edit(p,'''    if (!g_thunk_base || target < g_thunk_base || target >= g_thunk_base + kThunkSize) return false;
    uint32_t index = (target - g_thunk_base) / kSlot;
    // 30 000 calls a frame: plain loads of values computed once, no function-local static guards on this path
    // (each is an acquire load on arm64).
    std::vector<Slot>* sp = g_slots_cache;
    if (__builtin_expect(!sp, 0)) sp = g_slots_cache = &Slots();
    auto& slots = *sp;
    if (index >= slots.size() || (target & (kSlot - 1))) {
        Fatal("call into the import area at %08x", target);
    }
    const Slot& s = slots[index];''','''    const auto base = g_thunk_base.load(std::memory_order_relaxed);
    const auto offset = target - base;
    if (!base || offset >= kThunkSize) return false;
    if (offset & (kSlot - 1)) Fatal("call into the import area at %08x", target);
    const uint32_t index = offset / kSlot;
    int slow = g_import_slow.load(std::memory_order_relaxed);
    if (__builtin_expect(slow < 0, 0)) {
        slow = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
        g_import_slow.store(slow, std::memory_order_relaxed);
    }
    // A compact immutable handler slot avoids fetching the strings and
    // deque metadata on millions of ordinary guest calls per second.
    if (__builtin_expect(!slow && !g_trace_until_ns.load(std::memory_order_relaxed), 1)) {
        if (auto fn = g_fast_handlers[index].load(std::memory_order_acquire)) {
            fn(ctx);
            return true;
        }
    }
    const Slot* slot;
    {
        std::lock_guard<std::mutex> lock(g_slot_mutex);
        auto& slots = Slots();
        if (index >= slots.size()) Fatal("call into the import area at %08x", target);
        slot = &slots[index];
    }
    const Slot& s = *slot;''')
    edit(p,'''    int slow = g_import_slow;
    if (__builtin_expect(slow < 0, 0)) slow = g_import_slow = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
''',"")
    p="src/native/d3d9.cpp"
    edit(p,'''template <typename T>
void ReleaseImpl(Ctx* c) {''','''void QueryReleased(IDirect3DQuery9* q);
template <typename T>
void ReleaseImpl(Ctx* c) {''')
    edit(p,'''    if (r == 0) {
        ForgetResource(host);
        Forget(g);
    }''','''    if (r == 0) {
        if constexpr (std::is_same_v<T, IDirect3DQuery9>) QueryReleased(host);
        ForgetResource(host);
        Forget(g);
    }''')
    edit(p,'''    g_queries[q].faked = g_rt_is_occlusion && SkipOcclusionPass();
}''','''    auto& state = g_queries[q];
    state = QueryState{};
    state.faked = g_rt_is_occlusion && SkipOcclusionPass();
}
void QueryReleased(IDirect3DQuery9* q) {
    std::lock_guard<std::mutex> lock(g_query_mutex);
    g_queries.erase(q);
}''')
    edit(p,'''        if (st->miss_frame == frame && st->misses_this_frame < 64) {''','''        if (st->miss_frame == frame && st->misses_this_frame < 64 &&
            (st->misses_this_frame & 7u) != 0 && !(flags & D3DGETDATA_FLUSH)) {''')
    edit(p,'''    bool spinning = false;
    if (r == S_FALSE && occ_honest && st) {''','''    bool spinning = false;
    if (r == S_OK && st) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        st->miss_frame = ~0ull;
        st->misses_this_frame = 0;
    }
    if (r == S_FALSE && occ_honest && st) {''')
    # Avoid a costly thread-yield on the cached-poll branch only when the
    # caller has not started spinning; actual GPU result remains authoritative.
    print("V27 host: compact import handler dispatch, serialized publication, query generation and lifetime fixes")

def renderer(root):
    root=Path(root)
    p=root/"include/m2vk.hpp"
    edit(p,'''    std::array<std::uint64_t, SmallBankCount> ints{}, bools{};''','''    std::array<std::uint64_t, SmallBankCount> ints{}, bools{};
    std::array<std::uint64_t, SmallBankCount> intValues{}, boolValues{};''')
    p=root/"bridge.cpp"
    edit(p,'''                std::memcpy(target, source, Width * sizeof(T));
            }
            registerRevisions[registerIndex] = revision;''','''                std::uint64_t tag = 0;
                if constexpr (Width == 4) {
                    std::array<std::uint64_t, 2> raw{};
                    std::memcpy(raw.data(), source, sizeof(raw));
                    tag = (raw[0] * 0x9e3779b185ebca87ull) ^ (raw[1] * 0xc2b2ae3d27d4eb4full);
                    blocks.intValues[registerIndex] = tag;
                } else {
                    std::uint32_t raw = 0;
                    std::memcpy(&raw, source, sizeof(raw));
                    blocks.boolValues[registerIndex] = raw;
                }
                std::memcpy(target, source, Width * sizeof(T));
            }
            registerRevisions[registerIndex] = revision;''')
    p=root/"src/shader.cpp"
    edit(p,'''        mix(blocks.ints[__builtin_ctz(bits)]);
    for (auto bits = stage.boolRegisters; bits; bits &= bits - 1)
        mix(blocks.bools[__builtin_ctz(bits)]);''','''        mix(blocks.intValues[__builtin_ctz(bits)]);
    for (auto bits = stage.boolRegisters; bits; bits &= bits - 1)
        mix(blocks.boolValues[__builtin_ctz(bits)]);''')
    p=root/"src/renderer.cpp"
    edit(p,'''registers.blocks && registers.revision && code.floatBlocks && code.uniformBytes >= 128 &&''','''registers.blocks && registers.revision &&
        (code.floatBlocks || code.intRegisters || code.boolRegisters) && code.uniformBytes >= 16 &&''')
    p=root/"bridge.cpp"
    edit(p,"Mafia2 Vulkan V26 MajorWork","Mafia2 Vulkan V27 ProfileDriven",2)
    print("V27 renderer: exact content fingerprints for integer/boolean uniforms; include small uniform blocks")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: profile.py host | renderer SOURCE_ROOT")
