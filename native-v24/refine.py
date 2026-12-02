#!/usr/bin/env python3
"""V24: direct guest geometry storage, bounded texture lock copies,
strict render-state correctness and opt-in diagnostics. No quality cuts."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/d3d9.cpp"
    edit(p,'#include "win.h"','#include "win.h"\n\n'+'''// Bridge allocations use the same arena as the guest and the old mirrors.
extern "C" __attribute__((visibility("default"))) void* m2vkGuestGeometryAlloc(uint32_t size) {
    static const bool enabled = native::SettingInt("direct_geometry_storage", 1) != 0;
    if (!enabled || !size || size > 2u * 1024 * 1024) return nullptr;
    return native::Ptr<void>(native::HeapAlloc(size));
}
extern "C" __attribute__((visibility("default"))) void m2vkGuestGeometryFree(void* ptr) {
    const auto address = reinterpret_cast<uintptr_t>(ptr);
    if (address > native::kGuestBase && address - native::kGuestBase <= UINT32_MAX)
        native::HeapFree(static_cast<uint32_t>(address - native::kGuestBase));
}
extern "C" int m2vkDirectGeometryBuffer(void* object, int indexBuffer);
''')
    edit(p,'''    if (SUCCEEDED(hr)) {
        Desc d;
        b->GetDesc(&d);''','''    if (SUCCEEDED(hr)) {
        // The renderer owns the allocation; the game gets its native
        // 32-bit guest address. No mirror allocation, lookup or copy.
        const auto address = reinterpret_cast<uintptr_t>(p);
        if (address > kGuestBase && address - kGuestBase <= UINT32_MAX) {
            W32(out, static_cast<uint32_t>(address - kGuestBase));
            Return(c, uint32_t(hr), 5);
            return;
        }
        Desc d;
        b->GetDesc(&d);''')
    edit(p,'''    if (!MirrorUnlock(b)) ShadowUnlock(b, 0);
    Return(c, uint32_t(b->Unlock()), 1);''','''    if (!m2vkDirectGeometryBuffer(b, std::is_same_v<T, IDirect3DIndexBuffer9> ? 1 : 0)) {
        if (!MirrorUnlock(b)) ShadowUnlock(b, 0);
    }
    Return(c, uint32_t(b->Unlock()), 1);''')
    # A rectangle's pointer is already offset horizontally. Pitch * rows
    # incorrectly includes the last row's trailing bytes and can go past the
    # texture allocation. Copy only actual pixels/blocks, preserving gaps.
    edit(p,'''    bool write_back = false;
};
std::map<std::pair<void*, uint32_t>, Shadow>''','''    bool write_back = false;
    uint32_t row_bytes = 0, pitch = 0, rows = 0;
};
std::map<std::pair<void*, uint32_t>, Shadow>''')
    edit(p,'''void ShadowCopy(void* dst, const void* src, uint32_t size) {
    auto t0 = std::chrono::steady_clock::now();
    memcpy(dst, src, size);
    g_hitch_copied.fetch_add(size, std::memory_order_relaxed);
    g_shadow_ns.fetch_add(uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count()), std::memory_order_relaxed);
    g_shadow_bytes.fetch_add(size, std::memory_order_relaxed);
}''','''bool PerfStatsOn() {
    static const bool on = SettingInt("perf_stats", 0) != 0;
    return on;
}
void ShadowCopy(void* dst, const void* src, uint32_t size,
                uint32_t row_bytes = 0, uint32_t pitch = 0, uint32_t rows = 0) {
    const bool stats = PerfStatsOn();
    const auto t0 = stats ? std::chrono::steady_clock::now() : std::chrono::steady_clock::time_point{};
    uint32_t copied = size;
    if (rows && row_bytes && row_bytes < pitch) {
        auto* d = static_cast<uint8_t*>(dst);
        const auto* s = static_cast<const uint8_t*>(src);
        for (uint32_t y = 0; y < rows; ++y)
            memcpy(d + size_t(y) * pitch, s + size_t(y) * pitch, row_bytes);
        copied = rows * row_bytes;
    } else {
        memcpy(dst, src, size);
    }
    if (stats) {
        g_hitch_copied.fetch_add(copied, std::memory_order_relaxed);
        g_shadow_ns.fetch_add(uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count()), std::memory_order_relaxed);
        g_shadow_bytes.fetch_add(copied, std::memory_order_relaxed);
    }
}''')
    edit(p,'''uint32_t ShadowLock(void* object, uint32_t sub, void* host, uint32_t size, DWORD flags, uint32_t reach = 0) {''','''uint32_t ShadowLock(void* object, uint32_t sub, void* host, uint32_t size, DWORD flags, uint32_t reach = 0,
                    uint32_t row_bytes = 0, uint32_t pitch = 0, uint32_t rows = 0) {''')
    edit(p,'''        s.size = size;
        s.host = host;''','''        s.size = size;
        s.row_bytes = row_bytes;
        s.pitch = pitch;
        s.rows = rows;
        s.host = host;''')
    edit(p,'''    if (copying.owns_lock()) ShadowCopy(Ptr<void>(guest), host, size);
    g_shadow_calls.fetch_add(1, std::memory_order_relaxed);''','''    if (copying.owns_lock()) ShadowCopy(Ptr<void>(guest), host, size, row_bytes, pitch, rows);
    if (PerfStatsOn()) g_shadow_calls.fetch_add(1, std::memory_order_relaxed);''')
    edit(p,'''    uint32_t guest, size;
    std::shared_lock<std::shared_mutex> copying(g_copy_rw, std::defer_lock);''','''    uint32_t guest, size, row_bytes, pitch, rows;
    std::shared_lock<std::shared_mutex> copying(g_copy_rw, std::defer_lock);''')
    edit(p,'''        size = s.write_back ? s.size : 0;
        s.host = nullptr;''','''        size = s.write_back ? s.size : 0;
        row_bytes = s.row_bytes;
        pitch = s.pitch;
        rows = s.rows;
        s.host = nullptr;''')
    edit(p,'''    if (size) ShadowCopy(host, Ptr<void>(guest), size);''','''    if (size) ShadowCopy(host, Ptr<void>(guest), size, row_bytes, pitch, rows);''')
    edit(p,'''        uint32_t size = uint32_t(lr.Pitch) * RectRows(desc, rect);''','''        const uint32_t pitch = uint32_t(lr.Pitch);
        const uint32_t rows = RectRows(desc, rect);
        uint32_t row_bytes = pitch;
        if (rect) {
            const uint32_t block = IsBlockCompressed(desc.Format) ? 4u : 1u;
            const uint32_t full_blocks = (desc.Width + block - 1) / block;
            const uint32_t rect_blocks = (uint32_t(rect->right - rect->left) + block - 1) / block;
            // Native bridge stores tightly packed mip rows. Derive format
            // width from the actual pitch, including BC1/BC2/BC3.
            if (full_blocks && pitch % full_blocks == 0)
                row_bytes = std::min(pitch, rect_blocks * (pitch / full_blocks));
        }
        const uint32_t size = rows ? (rows - 1) * pitch + row_bytes : 0;''')
    edit(p,'''        W32(out + 4, ShadowLock(object, sub, lr.pBits, size, flags));''','''        W32(out + 4, ShadowLock(object, sub, lr.pBits, size, flags, 0, row_bytes, pitch, rows));''')
    edit(p,'''    ++g_mirror_fills;''','''    if (PerfStatsOn()) g_mirror_fills.fetch_add(1, std::memory_order_relaxed);''')
    edit(p,'''    g_shadow_calls.fetch_add(1, std::memory_order_relaxed);
    return guest + offset;''','''    if (PerfStatsOn()) g_shadow_calls.fetch_add(1, std::memory_order_relaxed);
    return guest + offset;''')
    # Preserve the FPS overlay, driver confirmation, autoplay and error
    # logs. Disable only the optional per-frame diagnostics.
    edit(p,'''    // A perf line every 10 s: frames per second and the frame count it was measured at.
    {
        static auto last = std::chrono::steady_clock::now();''','''    // Autoplay and driver confirmation are functional, not diagnostics.
    {
        static auto prev = std::chrono::steady_clock::now();
        const auto now = std::chrono::steady_clock::now();
        AutoplayFrame(std::chrono::duration<double, std::milli>(now - prev).count());
        prev = now;
    }
    if (frame == 300) VulkanDriverConfirm();
    // Detailed frame statistics are opt-in.
    if (PerfStatsOn()) {
        static auto last = std::chrono::steady_clock::now();''')
    edit(p,'''        AutoplayFrame(frame_ms);
        {   // per-frame deltas;''','''        {   // per-frame deltas;''')
    edit(p,'''        if (frame == 300) VulkanDriverConfirm();  // 300 frames on the chosen driver: Turnip works on this phone
''','')
    edit(p,'''    ++g_frame_draws;
    if (g_rt_is_shadow) ++g_frame_shadow_draws;''','''    if (PerfStatsOn()) {
        ++g_frame_draws;
        if (g_rt_is_shadow) ++g_frame_shadow_draws;
    }''')
    # Keep errors and the first diagnostic, remove repeated known warnings.
    p="src/native/m2_imports.cpp"
    edit(p,'''    Log("PhysX error %u: %s (%s:%d)", Arg(c, 0), Str(Arg(c, 1)), Arg(c, 2) ? Str(Arg(c, 2)) : "?", int(Arg(c, 3)));''','''    const char* message = Str(Arg(c, 1));
    static std::atomic<bool> moved_logged{false};
    if (Arg(c, 0) != 206 || strcmp(message, "Static actor moved") ||
        !moved_logged.exchange(true, std::memory_order_relaxed))
        Log("PhysX error %u: %s (%s:%d)", Arg(c, 0), message, Arg(c, 2) ? Str(Arg(c, 2)) : "?", int(Arg(c, 3)));''')
    # Audio still clips precisely as before, but no peak scanning and
    # logging under the mixer lock unless explicitly requested.
    p="src/native/dsound.cpp"
    edit(p,'''std::atomic<uint32_t> g_lock_calls{0}, g_pos_calls{0};''','''bool AudioStatsOn() {
    static const bool on = SettingInt("perf_stats", 0) != 0;
    return on;
}
std::atomic<uint32_t> g_lock_calls{0}, g_pos_calls{0};''')
    edit(p,'''    float peak = 0;
    for (int i = 0; i < 2 * frames; ++i) {
        out[i] = out[i] > 1.0f ? 1.0f : out[i] < -1.0f ? -1.0f : out[i];
        peak = std::max(peak, std::fabs(out[i]));
    }''','''    const bool stats = AudioStatsOn();
    float peak = 0;
    for (int i = 0; i < 2 * frames; ++i) {
        out[i] = out[i] > 1.0f ? 1.0f : out[i] < -1.0f ? -1.0f : out[i];
        if (stats) peak = std::max(peak, std::fabs(out[i]));
    }
    if (!stats) return;''')
    edit(p,"    ++g_pos_calls;","    if (AudioStatsOn()) g_pos_calls.fetch_add(1, std::memory_order_relaxed);")
    edit(p,"    ++g_lock_calls;","    if (AudioStatsOn()) g_lock_calls.fetch_add(1, std::memory_order_relaxed);")
    print("V24 host: shared geometry, row-bounded texture locks, opt-in telemetry/audio statistics")

def renderer(root):
    root=Path(root)
    p=root/"bridge.cpp"
    # GeometryStorage retains the vector fallback, with bounded guest arena
    # use. All upload and revision logic sees exactly the same bytes.
    edit(p,'''template <class T, class Desc, D3DRESOURCETYPE Type> struct Buffer final''','''struct GuestGeometryApi {
    using Allocate = void* (*)(uint32_t);
    using Free = void (*)(void*);
    Allocate allocate = nullptr;
    Free release = nullptr;
    std::atomic<std::size_t> liveBytes{0};
    GuestGeometryApi() {
#if defined(__ANDROID__)
        if (auto* host = dlopen("libmain.so", RTLD_NOW | RTLD_NOLOAD)) {
            allocate = reinterpret_cast<Allocate>(dlsym(host, "m2vkGuestGeometryAlloc"));
            release = reinterpret_cast<Free>(dlsym(host, "m2vkGuestGeometryFree"));
            // Hold the host reference for the lifetime of the bridge.
        }
#endif
    }
};
GuestGeometryApi& guestGeometryApi() {
    // Deliberately retain the API object until process exit.
    static auto* api = new GuestGeometryApi;
    return *api;
}
struct GeometryStorage {
    std::vector<unsigned char> ordinary;
    unsigned char* guest = nullptr;
    const std::size_t length;
    explicit GeometryStorage(std::size_t size) : length(size) {
        constexpr std::size_t Budget = 96 * 1024 * 1024;
        auto& api = guestGeometryApi();
        if (size && size <= 2 * 1024 * 1024 && api.allocate && api.release) {
            auto used = api.liveBytes.load(std::memory_order_relaxed);
            while (used <= Budget - size) {
                if (api.liveBytes.compare_exchange_weak(used, used + size, std::memory_order_relaxed)) {
                    guest = static_cast<unsigned char*>(api.allocate(static_cast<uint32_t>(size)));
                    if (guest) std::memset(guest, 0, size);
                    else api.liveBytes.fetch_sub(size, std::memory_order_relaxed);
                    break;
                }
            }
        }
        if (!guest) ordinary.resize(size);
    }
    GeometryStorage(const GeometryStorage&) = delete;
    GeometryStorage& operator=(const GeometryStorage&) = delete;
    ~GeometryStorage() {
        if (guest) {
            auto& api = guestGeometryApi();
            api.release(guest);
            api.liveBytes.fetch_sub(length, std::memory_order_relaxed);
        }
    }
    bool direct() const noexcept { return guest != nullptr; }
    std::size_t size() const noexcept { return length; }
    unsigned char* data() noexcept { return guest ? guest : ordinary.data(); }
    const unsigned char* data() const noexcept { return guest ? guest : ordinary.data(); }
    unsigned char* begin() noexcept { return data(); }
    unsigned char* end() noexcept { return data() + length; }
};
m2vk::Bytes bytes(const GeometryStorage& value) {
    return {value.data(), value.size()};
}
template <class T, class Desc, D3DRESOURCETYPE Type> struct Buffer final''')
    edit(p,'''    static constexpr std::size_t RevisionBlockBytes = 256;
    Desc desc{};
    std::vector<unsigned char> data;''','''    static constexpr std::size_t RevisionBlockBytes = 256;
    Desc desc{};
    GeometryStorage data;''')
    edit(p,'''extern "C" M2VK_API IDirect3D9 *WINAPI Direct3DCreate9(UINT version) {''','''extern "C" M2VK_API int m2vkDirectGeometryBuffer(void* object, int indexBuffer) {
    if (!object) return 0;
    if (indexBuffer) {
        auto* buffer = dynamic_cast<IB*>(static_cast<IDirect3DIndexBuffer9*>(object));
        return buffer && buffer->data.direct();
    }
    auto* buffer = dynamic_cast<VB*>(static_cast<IDirect3DVertexBuffer9*>(object));
    return buffer && buffer->data.direct();
}
extern "C" M2VK_API IDirect3D9 *WINAPI Direct3DCreate9(UINT version) {''')
    # Exact scissor semantics. Zero extent means "default" in renderer;
    # explicitly empty enabled scissor must therefore be represented as a
    # rectangle wholly outside the target, not as the default viewport.
    edit(p,'''        if (state[D3DRS_SCISSORTESTENABLE] && scissor.left >= 0 && scissor.top >= 0 &&
            scissor.right > scissor.left && scissor.bottom > scissor.top)
            drawScissor = {{scissor.left, scissor.top},
                           {UINT(scissor.right - scissor.left), UINT(scissor.bottom - scissor.top)}};''','''        if (state[D3DRS_SCISSORTESTENABLE]) {
            if (scissor.right > scissor.left && scissor.bottom > scissor.top)
                drawScissor = {{scissor.left, scissor.top},
                               {UINT(int64_t(scissor.right) - scissor.left), UINT(int64_t(scissor.bottom) - scissor.top)}};
            else
                drawScissor = {{INT32_MAX, INT32_MAX}, {1, 1}};
        }''')
    # Driver timestamps/display statistics are opt-in, not necessary
    # for actual frame pacing. Preserve explicit profiling and error logs.
    edit(p,'''    bool compositorScaling = false, detailedDrawTiming = false;''','''    bool compositorScaling = false, detailedDrawTiming = false, sustainDiagnostics = false;''')
    edit(p,'''            o.sampleFrameTiming = true;''','''            sustainDiagnostics = gameMarker("mafia2-vulkan-diagnostics.enable") ||
                gameMarker("mafia2-vulkan-pass-profile.enable") ||
                gameMarker("mafia2-vulkan-profile.enable") ||
                std::getenv("MAFIA2RE_VULKAN_PROFILE");
            o.sampleFrameTiming = sustainDiagnostics;''')
    edit(p,'''            thermal.start();
            logHostPerformanceSettings();''','''            if (sustainDiagnostics) thermal.start();
            logHostPerformanceSettings();''')
    edit(p,'''            sampleSustainedPerformance();
            samplePerformance();''','''            if (sustainDiagnostics) sampleSustainedPerformance();
            if (profile) samplePerformance();''')
    edit(p,'''        DrawTimingSample drawProbe(androidSurface ? &drawTiming : nullptr, detailedDrawTiming);''','''        DrawTimingSample drawProbe(androidSurface && sustainDiagnostics ? &drawTiming : nullptr, detailedDrawTiming);''')
    edit(p,'''            ++device.queryGetDataCalls;''','''            if (device.sustainDiagnostics) ++device.queryGetDataCalls;''')
    # Eliminate most repeated draw-rectangle refresh work while maintaining
    # the exact viewport/scissor state. No shader/texture quality changes.
    edit(p,'''        scissor = *p;
        drawRectsDirty = true;
        return D3D_OK;''','''        if (std::memcmp(&scissor, p, sizeof(scissor))) {
            scissor = *p;
            drawRectsDirty = true;
        }
        return D3D_OK;''')
    edit(p,"Mafia2 Vulkan V23 UltraEfficiency","Mafia2 Vulkan V24 SharedGeometry Correctness",2)
    p=root/"src/renderer.cpp"
    # Restrict forced early depth tests and batching on cases where
    # stencil/alpha/blending can make reordering visible.
    edit(p,'''    const bool earlyCutout = vk.options.earlyCutoutTests && !vk.queryActive && !depthWrite && !stencilWrite &&''',
         '''    const bool earlyCutout = vk.options.earlyCutoutTests && !vk.queryActive && !state.stencilTest &&
        !depthWrite && !stencilWrite &&''')
    edit(p,'''    const bool earlyOpaque = vk.options.earlyOpaqueDepth && work::opaqueEarlyDepth(''',
         '''    const bool earlyOpaque = vk.options.earlyOpaqueDepth && !state.stencilTest && !state.blend &&
        work::opaqueEarlyDepth(''')
    edit(p,'''    if (!options.batchAdjacentIndexedDraws || queryActive || !info.pipelineRevision ||
        info.state.topology''','''    if (!options.batchAdjacentIndexedDraws || queryActive || !info.pipelineRevision ||
        info.state.stencilTest || info.state.blend ||
        info.state.alphaCompare != VK_COMPARE_OP_ALWAYS ||
        program.code.pixel.discardsFragments || program.code.pixel.writesDepth ||
        info.state.topology''')
    # Include uniform extent in the exact layout cache key.
    edit(p,'''    std::uint32_t stage;
    std::array<UniformBinding, FrameCount> bindings{};''','''    std::uint32_t stage;
    std::uint32_t bytes = 0;
    std::array<UniformBinding, FrameCount> bindings{};''')
    edit(p,'''    for (const auto& copy : code.uniforms) {
        mix(copy.bank);''','''    mix(code.uniformBytes);
    for (const auto& copy : code.uniforms) {
        mix(copy.bank);''')
    edit(p,'''        if (existing.stage == stage && existing.copies == code.uniforms && existing.literals == code.literals)''','''        if (existing.stage == stage && existing.bytes == code.uniformBytes &&
            existing.copies == code.uniforms && existing.literals == code.literals)''')
    edit(p,'''    layout->stage = stage;
    return uniformLayouts.emplace''','''    layout->stage = stage;
    layout->bytes = code.uniformBytes;
    return uniformLayouts.emplace''')
    # Explicitly invalidate old copy snapshots after a CPU texture update.
    edit(p,'''    texture.serial = vk.counters.frames + 1;
    vk.counters.textureBytes += changed;''','''    texture.serial = vk.counters.frames + 1;
    for (uint32_t layer = 0; layer < layers; ++layer) {
        if (dirtyMips[layer]) {
            ++texture.contentRevisions[layer];
            texture.lastCopies[layer] = {};
        }
    }
    vk.counters.textureBytes += changed;''')
    print("V24 renderer: shared guest geometry, strict scissor/depth/batch rules, exact uniform layout and diagnostics gating")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: refine.py host | renderer SOURCE_ROOT")
