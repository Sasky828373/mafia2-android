#!/usr/bin/env python3
"""V29: exact CPU dispatch and uniform comparison work reduction."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p = Path(path)
    s = p.read_text()
    if s.count(old) != n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

def host():
    p = "src/native/runtime.cpp"
    # The main thread builds the immutable dispatch table before starting
    # guest workers. Compact all entries only if every code offset fits.
    edit(p, "HashSlot* g_hash = nullptr;", """HashSlot* g_hash = nullptr;
std::uint64_t* g_compact_hash = nullptr;
uintptr_t g_compact_base = 0;
bool g_hash_ready = false;""")
    edit(p, """    if (&g_recomp_count_apex_particles && g_recomp_table_apex_particles) add(g_recomp_table_apex_particles, g_recomp_count_apex_particles);
}""", """    if (&g_recomp_count_apex_particles && g_recomp_table_apex_particles) add(g_recomp_table_apex_particles, g_recomp_count_apex_particles);
    constexpr size_t slots = size_t(1) << kHashBits;
    if (g_recomp_count) {
        const auto base = reinterpret_cast<uintptr_t>(g_recomp_table[0].fn);
        auto* compact = static_cast<std::uint64_t*>(calloc(slots, sizeof(std::uint64_t)));
        if (compact) {
            bool exact = true;
            for (size_t i = 0; i < slots; ++i) {
                if (!g_hash[i].va) continue;
                const auto address = reinterpret_cast<uintptr_t>(g_hash[i].fn);
                const auto off = static_cast<int32_t>(address - base);
                if (base + intptr_t(off) != address) { exact = false; break; }
                compact[i] = (uint64_t(g_hash[i].va) << 32) | uint32_t(off);
            }
            if (exact) {
                g_compact_base = base;
                g_compact_hash = compact;
                free(g_hash);
                g_hash = nullptr;
            } else {
                free(compact);
            }
        }
    }
    g_hash_ready = true;
}""")
    edit(p, "if (__builtin_expect(!g_hash, 0)) {", "if (__builtin_expect(!g_hash_ready, 0)) {")
    edit(p, """    for (uint32_t h = HashOf(target);; h = (h + 1) & ((1u << kHashBits) - 1)) {
        if (g_hash[h].va == target) {""", """    if (!target) return nullptr;
    if (g_compact_hash) {
        for (uint32_t h = HashOf(target);; h = (h + 1) & ((1u << kHashBits) - 1)) {
            const uint64_t entry = g_compact_hash[h];
            if (!entry) return nullptr;
            if (uint32_t(entry >> 32) == target) {
                const auto fn = reinterpret_cast<RecompFn>(g_compact_base + intptr_t(int32_t(uint32_t(entry))));
                const intptr_t off = reinterpret_cast<intptr_t>(fn) - intptr_t(base);
                if (off == intptr_t(int32_t(off)))
                    __atomic_store_n(&hot[hi], (uint64_t(target) << 32) | uint32_t(int32_t(off)), __ATOMIC_RELAXED);
                return fn;
            }
        }
    }
    for (uint32_t h = HashOf(target);; h = (h + 1) & ((1u << kHashBits) - 1)) {
        if (g_hash[h].va == target) {""")
    p = "src/native/d3d9.cpp"
    # Combine validation and lookup without re-reading guest memory or
    # the chunk pointer; preserve validity and dead-object semantics.
    edit(p, """    bool Valid(uint32_t i) const {
        return i < size_ && chunks_[i >> kBits].load(std::memory_order_acquire) != nullptr;
    }""", """    bool Valid(uint32_t i) const {
        return i < size_.load(std::memory_order_acquire) &&
               chunks_[i >> kBits].load(std::memory_order_acquire) != nullptr;
    }
    bool TryGet(uint32_t i, void*& out) const {
        if (i >= size_.load(std::memory_order_acquire)) return false;
        auto* chunk = chunks_[i >> kBits].load(std::memory_order_acquire);
        if (!chunk) return false;
        out = chunk[i & kMask].load(std::memory_order_acquire);
        return true;
    }""")
    edit(p, "        uint32_t i = size_;", "        uint32_t i = size_.load(std::memory_order_relaxed);")
    edit(p, "        ++size_;", "        size_.store(i + 1, std::memory_order_release);")
    edit(p, "    uint32_t size_ = 0;", "    std::atomic<uint32_t> size_{0};")
    edit(p, """    uint32_t index = R32(guest + 4);
    if (!g_hosts.Valid(index)) {""", """    uint32_t index = R32(guest + 4);
    void* object = nullptr;
    if (!g_hosts.TryGet(index, object)) {""")
    edit(p, "    return Host<T>(guest);", "    return static_cast<T*>(object);")
    # D3D bridge counters are purely diagnostic. Resolve the real handler
    # directly at vtable construction when API profiling is disabled.
    edit(p, """void InitD3D9Bridge() {
    for (const InterfaceDef& i : kInterfaces) {""", """void InitD3D9Bridge() {
    const bool api_stats = SettingInt("api_stats", 0) != 0;
    for (const InterfaceDef& i : kInterfaces) {""")
    edit(p, """            W32(vt + uint32_t(4 * k), ImportThunk("d3d9.com", n.c_str()));""", """            if (!api_stats && std::strcmp(i.name, "IDirect3DDevice9") == 0) {
                const ImportDef direct{"d3d9.com", n.c_str(), i.methods[k].fn};
                RegisterImports(&direct, 1);
            }
            W32(vt + uint32_t(4 * k), ImportThunk("d3d9.com", n.c_str()));""")
    print("V29 host: exact compact dispatch with fallback; one checked D3D object lookup; direct non-profiled D3D handlers")

def renderer(root):
    root = Path(root)
    p = root / "src/shader.cpp"
    # Match the exact representation written by packUniforms for boolean
    # and absent registers without packing an entire temporary buffer.
    # Literal overlays retain the original general path.
    edit(p, """            const std::size_t length = std::size_t(uniform.count) * 16;
            const std::size_t first = std::size_t(uniform.first) * 16;
            if (uniform.bank == MOJOSHADER_UNIFORM_BOOL || !bank.data ||
                first > bank.size || length > bank.size - first)
                break;
            if (std::memcmp(previous + offset, static_cast<const std::uint8_t*>(bank.data) + first, length))
                return false;
            offset += length;""", """            const std::size_t length = std::size_t(uniform.count) * 16;
            if (offset > stage.uniformBytes || length > stage.uniformBytes - offset)
                break;
            const bool scalar = uniform.bank == MOJOSHADER_UNIFORM_BOOL;
            const std::size_t stride = scalar ? 4 : 16;
            const std::size_t count = bank.size / stride;
            const std::size_t available = bank.data && uniform.first < count ?
                std::min<std::size_t>(uniform.count, count - uniform.first) : 0;
            const auto* src = static_cast<const std::uint8_t*>(bank.data);
            const auto* dst = previous + offset;
            if (scalar) {
                for (std::size_t j = 0; j < available; ++j) {
                    std::uint32_t value;
                    std::memcpy(&value, src + (uniform.first + j) * 4, 4);
                    const std::uint32_t expected[4] = {value != 0 ? 1u : 0u, 0, 0, 0};
                    if (std::memcmp(dst + j * 16, expected, 16)) return false;
                }
            } else if (available && std::memcmp(dst, src + std::size_t(uniform.first) * 16, available * 16)) {
                return false;
            }
            constexpr std::uint8_t zero[16] = {};
            for (std::size_t j = available; j < uniform.count; ++j)
                if (std::memcmp(dst + j * 16, zero, 16)) return false;
            offset += length;""")
    p = root / "bridge.cpp"
    edit(p, "Mafia2 Vulkan V28 UniformReuse", "Mafia2 Vulkan V29 WorkReduction", 2)
    print("V29 renderer: exact direct comparison of scalar and missing uniforms; no temporary packing on cache hits")

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "host":
        host()
    elif len(sys.argv) == 3 and sys.argv[1] == "renderer":
        renderer(sys.argv[2])
    else:
        raise SystemExit("usage: work_reduction.py host | renderer SOURCE_ROOT")
