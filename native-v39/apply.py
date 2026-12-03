#!/usr/bin/env python3
"""V39: enable the tested native streaming decoder and reduce measurement overhead."""
import argparse
from pathlib import Path

def edit(path, old, new, count=1):
    source = path.read_text()
    actual = source.count(old)
    if actual != count:
        raise RuntimeError(f"{path}: expected {count}, found {actual}: {old[:120]}")
    path.write_text(source.replace(old, new))

def renderer(root):
    p = root / "bridge.cpp"
    edit(p, "Mafia2 Vulkan V38 GeometryDepth", "Mafia2 Vulkan V39 NativeStream", 2)
    # Strictly guarded early depth only for read-only, opaque draws, without
    # stencil, coverage/alpha changes or query side effects. Keep V25's
    # broader early-test and attachment policies off.
    p = root / "include/m2vk.hpp"
    edit(p, "    bool sparseInteriorGeometry = false;",
         "    bool sparseInteriorGeometry = false;\n    bool strictEarlyReadDepth = false;")
    p = root / "src/renderer.cpp"
    edit(p, "    const bool earlyTests = earlyCutout || earlyOpaque;",
         """    const bool strictEarly = vk.options.strictEarlyReadDepth && !vk.queryActive &&
        !depthWrite && !state.stencilTest && !state.blend &&
        vk.renderDepthFormat != VK_FORMAT_UNDEFINED && state.depthTest &&
        state.depthCompare != VK_COMPARE_OP_ALWAYS && state.depthCompare != VK_COMPARE_OP_NEVER &&
        state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage();
    const bool earlyTests = earlyCutout || earlyOpaque || strictEarly;""")
    p = root / "bridge.cpp"
    # Opt-in until the target GPU has passed a scene A/B. The software
    # driver's general early-depth regression runs in every build.
    edit(p, '            o.sparseInteriorGeometry = !gameMarker("mafia2-vulkan-v38-reference-geometry.enable");',
         '''            o.sparseInteriorGeometry = !gameMarker("mafia2-vulkan-v38-reference-geometry.enable");
            o.strictEarlyReadDepth = gameMarker("mafia2-vulkan-v39-early-read-depth.enable");''')

def host(root):
    p = root / "src/native/m2_imports.cpp"
    edit(p, "#include <mutex>", "#include <mutex>\n#include <atomic>")
    edit(p, "static bool g_memmove_stats = false;", "static std::atomic<bool> g_memmove_stats{false};")
    edit(p, "    if (g_memmove_stats) {", "    if (g_memmove_stats.load(std::memory_order_relaxed)) {")
    edit(p, "    g_memmove_stats = true;", "    g_memmove_stats.store(true, std::memory_order_relaxed);")
    edit(p, '''    static const bool enabled = native::SettingInt("v35_native_inflate", 0) != 0 || [] {
        if (FILE* f=std::fopen("mafia2-v35-native-inflate.enable","rb")) {
            std::fclose(f); return true;
        }
        return false;
    }();''', '''    static const bool enabled = [] {
        if (FILE* f=std::fopen("mafia2-v39-reference-inflate.enable","rb")) {
            std::fclose(f); return false;
        }
        const bool on = native::SettingInt("v39_native_inflate", 1) != 0;
        native::Log("V39 streaming: %s", on ? "guarded native DEFLATE" : "reference guest DEFLATE");
        return on;
    }();''')
    # The complete stream/state fields must be addressable before reading
    # them. Keep the existing overflow, alias and dictionary fallbacks.
    edit(p, "if (!z || z>UINT32_MAX-28) return 0;", "if (!z || z>UINT32_MAX-31) return 0;")
    edit(p, "if (!state || state>UINT32_MAX-0x58 || R32(state)!=18) return 0;",
         "if (!state || state>UINT32_MAX-0x5b || R32(state)!=18) return 0;")
    p = root / "src/native/profiler.cpp"
    edit(p, '''    t.it_interval.tv_usec = 1000;
    t.it_value.tv_usec = 1000;
    setitimer(ITIMER_PROF, &t, nullptr);''', '''    // Full captures retain the old 1 ms cadence; normal opt-in profiling
    // uses 4 ms to reduce signal interruptions on the game threads.
    const int interval = std::clamp(SettingInt("cpu_profile_interval_ms", fullDiagnostic ? 1 : 4), 1, 100);
    t.it_interval.tv_usec = interval * 1000;
    t.it_value.tv_usec = interval * 1000;
    if (setitimer(ITIMER_PROF, &t, nullptr) != 0) {
        Log("profiler: cannot arm CPU timer");
        return;
    }''')
    edit(p, 'Log("profiler: sampling every 1 ms of CPU time, module base %lx", (unsigned long)g_base);',
         'Log("profiler: sampling every %d ms of CPU time, module base %lx", interval, (unsigned long)g_base);')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("renderer", "host"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    globals()[args.component](args.root)
    print(f"V39 {args.component} applied")
