#!/usr/bin/env python3
"""V23: preserve V22 coverage and rendering, reduce repeated work.
No fabricated query results, no extra graphics cuts, no weakened guest ordering.
"""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def tune():
    p="src/native/Makefile"
    edit(p,"ARM_ARCH ?= armv8.2-a+rcpc","ARM_ARCH ?= armv8.2-a+rcpc\nARM_TUNE ?= cortex-a76")
    edit(p,"-mtune=cortex-a76","-mtune=$(ARM_TUNE)")
    print("V23: tune parameter retains original ISA and TSO")

def host():
    p="src/native/main.cpp"
    # Allow Android to schedule across all permitted cores rather than force
    # every hot thread onto the same two largest cores from older INI files.
    # An explicit opt-out restores the original behavior.
    edit(p,'''    return native::SettingInt("big_cores", 0) && !native::SettingInt("battery_saver", 0);''',
         '''    static const bool automatic = native::SettingInt("efficiency_scheduler", 1) != 0;
    return !automatic && native::SettingInt("big_cores", 0) && !native::SettingInt("battery_saver", 0);''')
    # Retain exact priority semantics and ADPF. Do not force a CPU frequency.
    p="src/native/d3d9.cpp"
    # For query statistics that do not synchronize application state, use
    # relaxed atomics instead of default sequential consistency.
    edit(p,"        if (spun.fetch_add(1) < 5) Log(","        if (spun.fetch_add(1, std::memory_order_relaxed) < 5) Log(")
    print("V23 host: automatic core scheduling, exact query statistics")

def renderer(root):
    root=Path(root); p=root/"src/renderer.cpp"
    # Break the long serial dependency chain in the 35/40-word descriptor
    # and pipeline hashes. Full array equality still determines cache hits.
    edit(p,'''        std::size_t hash = 2166136261u;
        for (auto value : key)
            hash = (hash ^ value) * 16777619u;
        return hash;''','''        if constexpr (N < 8) {
            std::size_t hash = 2166136261u;
            for (auto value : key)
                hash = (hash ^ value) * 16777619u;
            return hash;
        } else {
            std::uint64_t a = 0x243f6a8885a308d3ull;
            std::uint64_t b = 0x13198a2e03707344ull;
            std::uint64_t c = 0xa4093822299f31d0ull;
            std::uint64_t d = 0x082efa98ec4e6c89ull;
            constexpr std::uint64_t m = 0x9e3779b185ebca87ull;
            std::size_t i = 0;
            for (; i + 4 <= N; i += 4) {
                a = (a ^ key[i]) * m;
                b = (b ^ key[i+1]) * m;
                c = (c ^ key[i+2]) * m;
                d = (d ^ key[i+3]) * m;
            }
            std::uint64_t h = a ^ ((b << 13) | (b >> 51)) ^
                ((c << 29) | (c >> 35)) ^ ((d << 47) | (d >> 17));
            for (; i < N; ++i) h = (h ^ key[i]) * m;
            h ^= h >> 30; h *= 0xbf58476d1ce4e5b9ull;
            h ^= h >> 27; h *= 0x94d049bb133111ebull;
            return static_cast<std::size_t>(h ^ (h >> 31));
        }''')
    # Reuse a program's most recently selected exact canonical pipeline
    # key before invoking the hash map. No pipeline lifetime changes.
    edit(p,'''    std::unordered_map<PipelineKey, PipelineBinding, KeyHash> pipelines;''','''    std::unordered_map<PipelineKey, PipelineBinding, KeyHash> pipelines;
    PipelineKey recentPipelineKey{};
    PipelineBinding recentPipeline{};''')
    edit(p,'''    auto existing = program.pipelines.find(key);
    if (existing != program.pipelines.end())
        return existing->second;''','''    if (program.recentPipeline.handle && program.recentPipelineKey == key)
        return program.recentPipeline;
    auto existing = program.pipelines.find(key);
    if (existing != program.pipelines.end()) {
        program.recentPipelineKey = key;
        program.recentPipeline = existing->second;
        return existing->second;
    }''')
    edit(p,'''    ++counters.pipelines;
    return entry->second;''','''    ++counters.pipelines;
    program.recentPipelineKey = key;
    program.recentPipeline = entry->second;
    return entry->second;''')
    # A single optimized libc comparison is cheaper for entirely unchanged
    # cached coherent geometry than dozens of independent 64-byte probes.
    edit(p,'''                if (end - first <= 128 * 1024) {
                    // The GPU only reads resident geometry.''','''                if (end - first <= 128 * 1024) {
                    if (!std::memcmp(old + first, incoming + first, end - first)) {
                        vk.counters.unchangedGeometryBytes += end - first;
                        continue;
                    }
                    // The GPU only reads resident geometry.''')
    # Increase the same-frame CPU-side uniform snapshot capacity using
    # V22's bounded exact byte cache (not GPU-visible storage).
    edit(p,"constexpr std::uint32_t ShadowBudget = 512 * 1024;",
         "constexpr std::uint32_t ShadowBudget = 1024 * 1024;")
    p=root/"bridge.cpp"
    # Cache completed query results until reissue. Queries from the current
    # unsubmitted frame cannot be made ready by polling an older fence.
    # Pending queries share a bounded 100-us poll interval. FLUSH requests
    # retain immediate polling and the result is never synthesized.
    edit(p,'''    std::shared_ptr<m2vk::Coverage> coverage;
    std::recursive_mutex deviceMutex;''','''    std::shared_ptr<m2vk::Coverage> coverage;
    std::chrono::steady_clock::time_point lastCoveragePoll{};
    std::uint64_t lastCoveragePollFrame = UINT64_MAX;
    void pollCoverage(DWORD flags) {
        const auto submitted = renderer->frameNumber();
        if (renderer->completedFrameNumber() >= submitted)
            return;
        const auto now = std::chrono::steady_clock::now();
        if ((flags & D3DGETDATA_FLUSH) || lastCoveragePollFrame != submitted ||
            now - lastCoveragePoll >= std::chrono::microseconds(100)) {
            lastCoveragePollFrame = submitted;
            lastCoveragePoll = now;
            renderer->pollCompletedFrames();
        }
    }
    std::recursive_mutex deviceMutex;''')
    edit(p,'''    bool issued = false, ended = false;
    std::uint64_t frame = 0;''','''    bool issued = false, ended = false;
    bool resultReady = false;
    DWORD resultValue = 0;
    std::uint64_t frame = 0;''')
    edit(p,'''        return device.guard("Issue query", [&] {
            if (type == D3DQUERYTYPE_EVENT) {''','''        return device.guard("Issue query", [&] {
            resultReady = false;
            if (type == D3DQUERYTYPE_EVENT) {''')
    edit(p,'''            DWORD value = 0;
            if (type == D3DQUERYTYPE_EVENT) {
                if (device.renderer->completedFrameNumber() < frame &&
                    device.renderer->pollCompletedFrames() < frame)
                    return;
                value = TRUE;
            } else if (counter) {
                if (counter->pending) {
                    device.renderer->pollCompletedFrames();
                    if (counter->pending)
                        return;
                }
                value = static_cast<DWORD>(std::min<std::uint64_t>(counter->samples, UINT32_MAX));
            }
            if (out)
                std::memcpy(out, &value, sizeof(value));
            ready = true;''','''            if (!resultReady) {
                DWORD value = 0;
                if (type == D3DQUERYTYPE_EVENT) {
                    if (device.renderer->completedFrameNumber() < frame) {
                        if (frame > device.renderer->frameNumber())
                            return;
                        device.pollCoverage(flags);
                        if (device.renderer->completedFrameNumber() < frame)
                            return;
                    }
                    value = TRUE;
                } else if (counter) {
                    if (counter->pending) {
                        device.pollCoverage(flags);
                        if (counter->pending)
                            return;
                    }
                    value = static_cast<DWORD>(std::min<std::uint64_t>(counter->samples, UINT32_MAX));
                }
                resultValue = value;
                resultReady = true;
            }
            if (out)
                std::memcpy(out, &resultValue, sizeof(resultValue));
            ready = true;''')
    # A bounded, adaptive CPU comparison detects no-op buffer writes before
    # marking geometry dirty. Never compare a DISCARD lock, never modify
    # actual bytes, and back off on workloads where comparison is wasted.
    edit(p,'''    bool discardLock = false;
    struct IndexRange {''','''    bool discardLock = false;
    std::vector<unsigned char> lockSnapshot;
    bool snapshotValid = false;
    unsigned snapshotMisses = 0, snapshotCooldown = 0;
    struct IndexRange {''')
    edit(p,'''        discardLock = flags & D3DLOCK_DISCARD;
        *p = data.data() + o;''','''        discardLock = flags & D3DLOCK_DISCARD;
        snapshotValid = false;
        if (!readOnly && !discardLock && cached && lockEnd - lockStart <= 4096) {
            if (snapshotCooldown) {
                --snapshotCooldown;
            } else {
                try {
                    lockSnapshot.assign(data.begin() + lockStart, data.begin() + lockEnd);
                    snapshotValid = true;
                } catch (const std::bad_alloc&) {
                    snapshotCooldown = 64;
                }
            }
        }
        *p = data.data() + o;''')
    edit(p,'''        if (!readOnly) {
            edits.add(lockStart, lockEnd);''','''        if (snapshotValid) {
            snapshotValid = false;
            if (!std::memcmp(lockSnapshot.data(), data.data() + lockStart, lockEnd - lockStart)) {
                snapshotMisses = 0;
                locked = false;
                return D3D_OK;
            }
            if (++snapshotMisses >= 8) {
                snapshotMisses = 0;
                snapshotCooldown = 64;
            }
        }
        if (!readOnly) {
            edits.add(lockStart, lockEnd);''')
    edit(p,"Mafia2 Vulkan V22 FrameWork Fullscreen","Mafia2 Vulkan V23 UltraEfficiency",2)
    print("V23 Vulkan: exact pipeline reuse, parallel hashes, fewer query polls, adaptive no-op geometry updates")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="tune": tune()
    elif len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: efficiency.py tune | host | renderer SOURCE_ROOT")
