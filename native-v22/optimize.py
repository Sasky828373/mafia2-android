#!/usr/bin/env python3
"""V22 measured bottleneck reduction on top of the working V21 engine.

Keep shaders, texture quality, depth tests, draw order, and guest code unchanged.
All cache hits require byte-for-byte equality, not just a hash.
"""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:110]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/user32.cpp"
    edit(p,'''bool PresentRect(int* x, int* y, int* w, int* h) {
    if (g_window_w''','''bool PresentRect(int* x, int* y, int* w, int* h) {
#ifdef __ANDROID__
    // Keep the 16:9 guest render target but let the compositor fill the
    // landscape display. No larger render target or additional render pass.
    static const bool fill = SettingInt("fullscreen_fill", 1) != 0;
    if (fill) return false;
#endif
    if (g_window_w''')
    p="src/native/d3d9.cpp"
    # Query object reuse must not inherit "not ready" state from an old issue.
    edit(p,'''    g_queries[q].faked = g_rt_is_occlusion && SkipOcclusionPass();''','''    auto& state = g_queries[q];
    state = QueryState{};
    state.faked = g_rt_is_occlusion && SkipOcclusionPass();''')
    # Preserve honest results. Merge the two initial query-map critical
    # sections, and never retain an unordered_map element across unlocking.
    edit(p,'''    QueryState* st = nullptr;
    if (type == D3DQUERYTYPE_OCCLUSION) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        st = &g_queries[q];  // node-based map: the pointer stays valid
        if (st->faked) {
            if (Arg(c, 1) && Arg(c, 2) >= 4) W32(Arg(c, 1), 1000u);
            Return(c, 0, 4);
            return;
        }
    }
''','')
    edit(p,'''    if (occ_honest && st && repoll_cache) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (st->miss_frame == frame && st->misses_this_frame < 64) {
            ++st->misses_this_frame;''','''    if (type == D3DQUERYTYPE_OCCLUSION) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        auto& state = g_queries[q];
        if (state.faked) {
            if (Arg(c, 1) && Arg(c, 2) >= 4) W32(Arg(c, 1), 1000u);
            Return(c, 0, 4);
            return;
        }
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (occ_honest && repoll_cache && state.miss_frame == frame && state.misses_this_frame < 64) {
            ++state.misses_this_frame;''')
    edit(p,'''    if (r == S_FALSE && occ_honest && st) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (st->miss_frame == frame) ++st->misses_this_frame;
        else st->miss_frame = frame, st->misses_this_frame = 1;
        spinning = st->misses_this_frame >= 64;
    }''','''    if (r == S_FALSE && occ_honest) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        auto& state = g_queries[q];
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (state.miss_frame == frame) ++state.misses_this_frame;
        else state.miss_frame = frame, state.misses_this_frame = 1;
        spinning = state.misses_this_frame >= 64;
    }''')
    # Exclude actual present/pacing wait from the next CPU work-duration hint.
    # This avoids requesting peak CPU frequency just because vsync blocked.
    edit(p,'''    {
        static auto work_start = std::chrono::steady_clock::now();
        auto now = std::chrono::steady_clock::now();
        PerfHintFrame(std::chrono::duration_cast<std::chrono::nanoseconds>(now - work_start).count());
        work_start = now;
    }''','''    static auto work_start = std::chrono::steady_clock::now();
    {
        auto now = std::chrono::steady_clock::now();
        PerfHintFrame(std::chrono::duration_cast<std::chrono::nanoseconds>(now - work_start).count());
    }''')
    edit(p,'''    HRESULT hr = GuardedPresent([&] { return dev->Present(Ptr<RECT>(Arg(c, 1)), dst, nullptr, nullptr); });
    Return(c, uint32_t(hr), 5);''','''    HRESULT hr = GuardedPresent([&] { return dev->Present(Ptr<RECT>(Arg(c, 1)), dst, nullptr, nullptr); });
    work_start = std::chrono::steady_clock::now();
    Return(c, uint32_t(hr), 5);''')
    edit(p,'''    g_shadow_ns += uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count());
    g_shadow_bytes += size;''','''    g_shadow_ns.fetch_add(uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count()), std::memory_order_relaxed);
    g_shadow_bytes.fetch_add(size, std::memory_order_relaxed);''')
    edit(p,"    ++g_shadow_calls;","    g_shadow_calls.fetch_add(1, std::memory_order_relaxed);",2)
    edit(p,'perf: game created %u shaders, %.0f ms inside DXVK','perf: game created %u shaders, %.0f ms in native bridge')
    print("V22 host: fullscreen, query state, single lookup, work-duration and relaxed statistics")

def renderer(root):
    root=Path(root); p=root/"src/renderer.cpp"
    # Exact module interning. Multiple linked shader pairs and depth variants
    # often share a stage; avoid repeating SPIRV-Tools and vkCreateShaderModule.
    # Cache bounded to 4 MiB of keys, plus existing driver shader handles.
    edit(p,'''    std::vector<ProgramData> programs;''','''    std::vector<ProgramData> programs;
    struct SharedShaderModule {
        std::vector<std::uint32_t> words;
        VkShaderModule handle = VK_NULL_HANDLE;
    };
    std::unordered_multimap<std::uint64_t, SharedShaderModule> sharedShaderModules;
    std::unordered_set<VkShaderModule> sharedShaderHandles;
    std::size_t sharedShaderBytes = 0;
    void releaseShaderModule(VkShaderModule handle) {
        if (handle && !sharedShaderHandles.count(handle))
            DestroyShaderModule(device, handle, nullptr);
    }''')
    edit(p,'''    VkResult createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output);''','''    VkResult createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output);
    VkResult createOptimizedShaderUncached(const VkShaderModuleCreateInfo& original, VkShaderModule* output);''')
    edit(p,'''VkResult Renderer::Impl::createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output) {''','''VkResult Renderer::Impl::createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output) {
    constexpr std::size_t Limit = 4 * 1024 * 1024;
    if (original.pNext || original.flags || !original.pCode || !original.codeSize ||
        original.codeSize % 4 || original.codeSize > Limit)
        return createOptimizedShaderUncached(original, output);
    const auto count = original.codeSize / sizeof(std::uint32_t);
    std::uint64_t key = 14695981039346656037ull;
    for (std::size_t i = 0; i != count; ++i)
        key = (key ^ original.pCode[i]) * 1099511628211ull;
    const auto range = sharedShaderModules.equal_range(key);
    for (auto it = range.first; it != range.second; ++it) {
        const auto& entry = it->second;
        if (entry.words.size() == count &&
            std::memcmp(entry.words.data(), original.pCode, original.codeSize) == 0) {
            *output = entry.handle;
            return VK_SUCCESS;
        }
    }
    const auto status = createOptimizedShaderUncached(original, output);
    if (status == VK_SUCCESS && sharedShaderModules.size() < 2048 &&
        original.codeSize <= Limit - sharedShaderBytes) {
        try {
            SharedShaderModule entry;
            entry.words.assign(original.pCode, original.pCode + count);
            entry.handle = *output;
            const auto cached = sharedShaderModules.emplace(key, std::move(entry));
            try {
                sharedShaderHandles.insert(*output);
            } catch (...) {
                sharedShaderModules.erase(cached);
                throw;
            }
            sharedShaderBytes += original.codeSize;
        } catch (...) {
            // Cache allocation is optional; the caller owns this module.
        }
    }
    return status;
}

VkResult Renderer::Impl::createOptimizedShaderUncached(const VkShaderModuleCreateInfo& original, VkShaderModule* output) {''')
    edit(p,'''        DestroyShaderModule(device, entry.second, nullptr);''','''        releaseShaderModule(entry.second);''')
    edit(p,'''DestroyShaderModule(device, shader, nullptr);''','''releaseShaderModule(shader);''',3)
    edit(p,'''    for (auto& program : programs)
        freeProgram(program);''','''    for (auto& program : programs)
        freeProgram(program);
    for (const auto& entry : sharedShaderModules)
        DestroyShaderModule(device, entry.second.handle, nullptr);
    sharedShaderHandles.clear();
    sharedShaderModules.clear();''')
    # Same-frame uniform snapshots on write-combined Adreno memory. A bounded
    # ordinary RAM arena avoids slow GPU memory reads. Exact byte equality
    # checked by uniformsMatch; no fingerprint-only hits.
    edit(p,'''    std::uint32_t offset = 0, page = 0;
};

struct CachedUniformData''','''    std::uint32_t offset = 0, page = 0;
    std::uint32_t shadowOffset = UINT32_MAX;
};

struct CachedUniformData''')
    edit(p,'''    std::array<UniformSnapshot, 1024> uniformSnapshots{};''','''    std::array<UniformSnapshot, 1024> uniformSnapshots{};
    std::vector<std::uint8_t> uniformSnapshotShadow;
    std::uint32_t uniformSnapshotShadowUsed = 0;''')
    edit(p,'''    ++frame.uploadEpoch;''','''    ++frame.uploadEpoch;
    frame.uniformSnapshotShadowUsed = 0;''')
    edit(p,'''            // Do not read uncached GPU memory; cross-frame cache has a CPU shadow.
            if (!frame.uploads[candidate.page].buffer.hostCached) continue;
            const auto* previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped);
            if (uniformsMatch(code, registers, previous + candidate.offset)) {''','''            const std::uint8_t* previous = nullptr;
            if (candidate.shadowOffset != UINT32_MAX) {
                if (candidate.shadowOffset > frame.uniformSnapshotShadowUsed ||
                    code.uniformBytes > frame.uniformSnapshotShadowUsed - candidate.shadowOffset)
                    continue;
                previous = frame.uniformSnapshotShadow.data() + candidate.shadowOffset;
            } else if (frame.uploads[candidate.page].buffer.hostCached) {
                previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped) + candidate.offset;
            }
            if (previous && uniformsMatch(code, registers, previous)) {''')
    edit(p,'''    packUniforms(code, registers, slice.data);
    result.offset = static_cast<std::uint32_t>(slice.offset);
    result.page = slice.page;
    if (cached && frame.uploads[result.page].buffer.hostCached)
        *cached = {&layout, frame.uploadEpoch, fingerprint, result.offset, result.page};''','''    result.offset = static_cast<std::uint32_t>(slice.offset);
    result.page = slice.page;
    constexpr std::uint32_t ShadowBudget = 512 * 1024;
    std::uint32_t shadowOffset = UINT32_MAX;
    auto* packed = slice.data;
    const bool hostCached = frame.uploads[result.page].buffer.hostCached;
    if (cached && !hostCached && code.uniformBytes <= 4096 &&
        code.uniformBytes <= ShadowBudget - frame.uniformSnapshotShadowUsed) {
        try {
            if (frame.uniformSnapshotShadow.empty())
                frame.uniformSnapshotShadow.resize(ShadowBudget);
            shadowOffset = frame.uniformSnapshotShadowUsed;
            frame.uniformSnapshotShadowUsed += code.uniformBytes;
            packed = frame.uniformSnapshotShadow.data() + shadowOffset;
        } catch (const std::bad_alloc&) {
            // No shadow under memory pressure; retain the ordinary upload.
        }
    }
    packUniforms(code, registers, packed);
    if (packed != slice.data)
        std::memcpy(slice.data, packed, code.uniformBytes);
    if (cached && (hostCached || shadowOffset != UINT32_MAX))
        *cached = {&layout, frame.uploadEpoch, fingerprint, result.offset, result.page, shadowOffset};''')
    # Prefer host-cached coherent memory only within the same device-local
    # memory class already preferred by the renderer. Then geometry
    # unchanged-range comparisons become usable on supported drivers.
    edit(p,'''            for (std::uint32_t i = 0; i != memory.memoryTypeCount; ++i) {
                if ((requirements.memoryTypeBits & (1u << i)) && (memory.memoryTypes[i].propertyFlags & flags) == flags) {
                    alloc.memoryTypeIndex = i;
                    break;
                }
            }''','''            bool foundLocal = false;
            for (std::uint32_t i = 0; i != memory.memoryTypeCount; ++i) {
                const auto properties = memory.memoryTypes[i].propertyFlags;
                if (!(requirements.memoryTypeBits & (1u << i)) || (properties & flags) != flags)
                    continue;
                if (!foundLocal) {
                    alloc.memoryTypeIndex = i;
                    foundLocal = true;
                }
                if (properties & VK_MEMORY_PROPERTY_HOST_CACHED_BIT) {
                    alloc.memoryTypeIndex = i;
                    break;
                }
            }''')
    # No extra instrumentation by default; keep the existing summary logs.
    edit(root/"bridge.cpp","Mafia2 Vulkan ProUBWC V19 ShaderWork","Mafia2 Vulkan V22 FrameWork Fullscreen",2)
    print("V22 Vulkan: exact shader module sharing, bounded CPU uniform snapshots, cached coherent geometry memory")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host":
        host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer":
        renderer(sys.argv[2])
    else:
        raise SystemExit("usage: optimize.py host | renderer SOURCE_ROOT")
