#!/usr/bin/env python3
"""V27: compact import dispatch and exact native rendering work reduction."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:100]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/imports.cpp"
    edit(p,"#include <map>","#include <map>\n#include <mutex>")
    edit(p,"uint32_t g_thunk_base = 0;","std::atomic<uint32_t> g_thunk_base{0};")
    edit(p,'''std::vector<Slot>* g_slots_cache = nullptr;  // Slots(), cached for DispatchImport
int g_import_slow = -1;  // DispatchImport: 1 when import tracing or profiling is on, -1 not known yet''','''// Slots are immutable once published. Keep their cold names separate from
// the compact atomic handler table. Registration and dynamic thunk creation
// may run concurrently with calls on guest threads.
std::atomic<ImportFn> g_fast_slots[kThunkSize / kSlot]{};
std::atomic<int> g_import_slow{-1};
std::recursive_mutex& SlotMutex() {
    static std::recursive_mutex mutex;
    return mutex;
}
std::map<std::string, uint32_t>& SlotIndices() {
    static std::map<std::string, uint32_t> indices;
    return indices;
}''')
    edit(p,'''    auto& slots = Slots();
    for (size_t k = 0; k < order.size() && k < 10; ++k) {''','''    {
    std::lock_guard<std::recursive_mutex> lock(SlotMutex());
    auto& slots = Slots();
    for (size_t k = 0; k < order.size() && k < 10; ++k) {''')
    edit(p,'''        line += buf;
    }
    Log("imports tid''','''        line += buf;
    }
    }
    Log("imports tid''')
    edit(p,'''void RegisterImports(const ImportDef* defs, size_t count) {
    for''','''void RegisterImports(const ImportDef* defs, size_t count) {
    std::lock_guard<std::recursive_mutex> lock(SlotMutex());
    for''')
    edit(p,'''uint32_t ImportThunk(const char* dll, const char* name) {
    if (!g_thunk_base) {
        g_thunk_base = PageAlloc(kThunkSize);
        if (!g_thunk_base) Fatal("cannot allocate the import thunk area");
    }
    std::string key = Key(dll, name);
    auto& slots = Slots();
    for (size_t i = 0; i < slots.size(); ++i) {
        if (slots[i].dll == dll && slots[i].name == name) return g_thunk_base + kSlot * uint32_t(i);
    }
    auto h = Handlers().find(key);
    slots.push_back({dll, name, h == Handlers().end() ? nullptr : h->second});
    uint32_t addr = g_thunk_base + kSlot * uint32_t(slots.size() - 1);''','''uint32_t ImportThunk(const char* dll, const char* name) {
    std::lock_guard<std::recursive_mutex> lock(SlotMutex());
    uint32_t base = g_thunk_base.load(std::memory_order_relaxed);
    if (!base) {
        base = PageAlloc(kThunkSize);
        if (!base) Fatal("cannot allocate the import thunk area");
        g_thunk_base.store(base, std::memory_order_release);
    }
    std::string key = Key(dll, name);
    auto& slots = Slots();
    auto& indices = SlotIndices();
    if (auto existing = indices.find(key); existing != indices.end())
        return base + kSlot * existing->second;
    if (slots.size() >= kThunkSize / kSlot) Fatal("import thunk area exhausted");
    const auto index = static_cast<uint32_t>(slots.size());
    auto h = Handlers().find(key);
    slots.push_back({dll, name, h == Handlers().end() ? nullptr : h->second});
    indices.emplace(std::move(key), index);
    uint32_t addr = base + kSlot * index;''')
    edit(p,'''    return addr;
}

bool HasImport(const char* dll, const char* name) { return Handlers().count(Key(dll, name)) != 0; }

bool InImportArea(uint32_t target) { return g_thunk_base && target >= g_thunk_base && target < g_thunk_base + kThunkSize; }

bool DispatchImport(Ctx* ctx, uint32_t target) {
    if (!g_thunk_base || target < g_thunk_base || target >= g_thunk_base + kThunkSize) return false;
    uint32_t index = (target - g_thunk_base) / kSlot;
    // 30 000 calls a frame: plain loads of values computed once, no function-local static guards on this path
    // (each is an acquire load on arm64).
    std::vector<Slot>* sp = g_slots_cache;
    if (__builtin_expect(!sp, 0)) sp = g_slots_cache = &Slots();
    auto& slots = *sp;
    if (index >= slots.size() || (target & (kSlot - 1))) {
        Fatal("call into the import area at %08x", target);
    }
    const Slot& s = slots[index];''','''    g_fast_slots[index].store(slots[index].fn, std::memory_order_release);
    return addr;
}

bool HasImport(const char* dll, const char* name) {
    std::lock_guard<std::recursive_mutex> lock(SlotMutex());
    return Handlers().count(Key(dll, name)) != 0;
}

bool InImportArea(uint32_t target) {
    const auto base = g_thunk_base.load(std::memory_order_acquire);
    return base && target - base < kThunkSize;
}

bool DispatchImport(Ctx* ctx, uint32_t target) {
    const auto base = g_thunk_base.load(std::memory_order_acquire);
    if (!base || target - base >= kThunkSize) return false;
    if (target & (kSlot - 1)) Fatal("call into the import area at %08x", target);
    const auto index = (target - base) / kSlot;
    int slow = g_import_slow.load(std::memory_order_relaxed);
    if (__builtin_expect(slow < 0, 0)) {
        slow = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
        g_import_slow.store(slow, std::memory_order_relaxed);
    }
    if (__builtin_expect(!slow && !g_trace_until_ns.load(std::memory_order_relaxed), 1)) {
        if (auto fn = g_fast_slots[index].load(std::memory_order_acquire)) {
            fn(ctx);
            return true;
        }
    }
    Slot s;
    {
        std::lock_guard<std::recursive_mutex> lock(SlotMutex());
        const auto& slots = Slots();
        if (index >= slots.size()) Fatal("call into the import area at %08x", target);
        s = slots[index];
    }''')
    edit(p,'''    int slow = g_import_slow;
    if (__builtin_expect(slow < 0, 0)) slow = g_import_slow = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
''','')
    # Avoid a string construction and redundant DLL lookup during image loading.
    p="src/native/kernel32.cpp"
    edit(p,'''ExtraDll* ExtraByName(const std::string& n) {
    for (ExtraDll& e : g_extra) if (n == e.name) return &e;
    return nullptr;
}''','''ExtraDll* ExtraByName(const char* n) {
    for (ExtraDll& e : g_extra) if (strcmp(n, e.name) == 0) return &e;
    return nullptr;
}
ExtraDll* ExtraByName(const std::string& n) { return ExtraByName(n.c_str()); }''')
    # On a slow indirect-cache miss, don't repeat the same lookup.
    p="src/native/runtime.cpp"
    edit(p,'''extern "C" void RecompDispatchSlowIC(Ctx* ctx, uint32_t target, uint64_t* ic) {''','''static void DispatchUnresolved(Ctx* ctx, uint32_t target);
static inline void CallImport(Ctx* ctx, uint32_t target) {
    Ctx* saved = tl_ctx;
    tl_ctx = ctx;
    native::DispatchImport(ctx, target);
    tl_ctx = saved;
}
extern "C" void RecompDispatchSlowIC(Ctx* ctx, uint32_t target, uint64_t* ic) {''')
    edit(p,'''    if (!native::InImportArea(target)) {
        if (RecompFn fn = RecompLookup(target)) {''','''    if (native::InImportArea(target)) {
        CallImport(ctx, target);
        return;
    }
    {
        if (RecompFn fn = RecompLookup(target)) {''')
    edit(p,'''    RecompDispatch(ctx, target);
}

extern "C" void RecompDispatch(Ctx* ctx, uint32_t target) {''','''    DispatchUnresolved(ctx, target);
}

extern "C" void RecompDispatch(Ctx* ctx, uint32_t target) {''')
    edit(p,'''        Ctx* saved = tl_ctx;
        tl_ctx = ctx;
        native::DispatchImport(ctx, target);
        tl_ctx = saved;
        return;
    }
    if (RecompFn fn = RecompLookup(target)) {
        fn(ctx);
        return;
    }
    uint32_t real = FollowThunks(target);''','''        CallImport(ctx, target);
        return;
    }
    if (RecompFn fn = RecompLookup(target)) {
        fn(ctx);
        return;
    }
    DispatchUnresolved(ctx, target);
}

static void DispatchUnresolved(Ctx* ctx, uint32_t target) {
    uint32_t real = FollowThunks(target);''')
    # Normal play is not a profiling session; preserve explicit user opt-in.
    print("V27 host: compact atomic import handlers, exact indexed thunk lookup, no duplicate indirect dispatch")
def renderer(root):
    root=Path(root)
    p=root/"src/renderer.cpp"
    # Exact redundant clears are independent of indexed-draw batching.
    # LastClear is reset on pass changes and every draw. Repeating the
    # identical value over a contained rectangle cannot alter pixels.
    edit(p,'''    if (vk.options.batchAdjacentIndexedDraws && (prior.aspects & aspects) == aspects &&''','''    if ((prior.aspects & aspects) == aspects &&''')
    # Avoid two lookups for each sampled image on a descriptor cache miss.
    # Store only local references: no lifetime extends beyond the call.
    edit(p,'''    const auto requested = key;
    for (std::uint32_t bits = stageCode.samplers; bits; bits &= bits - 1) {''','''    const auto requested = key;
    std::array<const TextureData*, 16> resolved{};
    for (std::uint32_t bits = stageCode.samplers; bits; bits &= bits - 1) {''')
    edit(p,'''        texture->second.serial = counters.frames + 1;
    }
    VkDescriptorSet descriptor''','''        texture->second.serial = counters.frames + 1;
        resolved[i] = &texture->second;
    }
    VkDescriptorSet descriptor''')
    edit(p,'''            const auto& texture = textures.at(bindings[i].image);
            const auto sampler = bindings[i].sampler;''','''            const auto& texture = *resolved[i];
            const auto sampler = bindings[i].sampler;''')
    # All actual descriptor bindings, draw order and image transitions remain unchanged.
    p=root/"bridge.cpp"
    edit(p,"Mafia2 Vulkan V26 MajorWork","Mafia2 Vulkan V27 MeasuredDispatch",2)
    print("V27 renderer: exact redundant clears, reuse resolved image metadata")
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: measured.py host | renderer SOURCE_ROOT")
