#!/usr/bin/env python3
"""V31: keep lossless compression, remove needless CPU pinning and exact copy work."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p = Path(path)
    s = p.read_text()
    if s.count(old) != n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

def host():
    p = "src/native/kernel32.cpp"
    # V23 stopped main-thread pinning but this separate path still forced
    # every above-normal guest worker onto the fastest cluster. Keep OS
    # priority hints; retain explicit legacy affinity and audio fallback.
    edit(p, '''        if (prio > 0) AvoidLittleCores(tid);''',
            '''        static const bool legacyAffinity = SettingInt("efficiency_scheduler", 1) == 0;
        // Preserve the critical audio feeder's affinity. Ordinary streaming
        // and worker threads can use all cores under the Android scheduler.
        if (prio >= 15 || (legacyAffinity && prio > 0)) AvoidLittleCores(tid);''')
    p = "src/native/perf_hint.cpp"
    edit(p, '#include <mutex>', '#include <mutex>\n#include <atomic>')
    edit(p, '''int64_t g_target_ns = 16666667;''',
            '''int64_t g_target_ns = 16666667;
int g_initial_fps = 120;''')
    edit(p, '''    g_target_ns = 1000000000ll / (fps_target > 0 ? fps_target : 60);''',
            '''    g_initial_fps = fps_target > 0 ? fps_target : 120;
    g_target_ns = 1000000000ll / g_initial_fps;''')
    edit(p, '''void PerfHintFrame(int64_t work_ns) {
    if (g_session && work_ns > 0) g_api.reportActual(g_session, work_ns);
}''',
            '''extern std::atomic<int> g_fps_limit;
void PerfHintFrame(int64_t work_ns) {
    if (!g_session || work_ns <= 0) return;
    const auto requested = g_fps_limit.load(std::memory_order_relaxed);
    const int fps = requested > 0 ? requested : g_initial_fps;
    const int64_t target = 1000000000ll / fps;
    if (target != g_target_ns && g_api.updateTarget(g_session, target) == 0)
        g_target_ns = target;
    g_api.reportActual(g_session, work_ns);
}''')
    p = "src/native/vulkan_driver.cpp"
    edit(p, '''        Log("vulkan: %s: Turnip with TU_DEBUG=%s", model.c_str(), getenv("TU_DEBUG"));''',
            '''        const char* debug = getenv("TU_DEBUG");
        Log("vulkan: %s: Turnip with TU_DEBUG=%s (driver selects UBWC/GMEM)", model.c_str(),
            debug ? debug : "(unset)");''')
    print("V31 host: scheduler flexibility for ordinary workers, live ADPF frame target, explicit driver status")

def renderer(root):
    root = Path(root)
    p = root / "src/renderer.cpp"
    # Diagnostic only. Do not force fixed-rate compression, change image
    # usage, or infer UBWC from a zero-initialized result on an old driver.
    edit(p, '''    bool mirrorClamp = false, hostQueryReset = false, colorLoadNone = false;''',
            '''    bool mirrorClamp = false, hostQueryReset = false, colorLoadNone = false;
#ifdef VK_EXT_image_compression_control
    PFN_vkGetImageSubresourceLayout2EXT queryCompression = nullptr;
    unsigned compressionSamples = 0;
#endif''')
    edit(p, '''    const char* extensions[5];''',
            '''    const char* extensions[6];
#ifdef VK_EXT_image_compression_control
    VkPhysicalDeviceImageCompressionControlFeaturesEXT compression{
        VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_IMAGE_COMPRESSION_CONTROL_FEATURES_EXT};
    bool compressionProbe = false;
    bool requestCompressionProbe = std::getenv("MAFIA2RE_UBWC_PROBE") != nullptr;
#if defined(__ANDROID__)
    if (auto* marker = std::fopen("mafia2-vulkan-ubwc.enable", "rb")) {
        std::fclose(marker);
        requestCompressionProbe = true;
    }
#endif
    if (requestCompressionProbe && supports(VK_EXT_IMAGE_COMPRESSION_CONTROL_EXTENSION_NAME, 1)) {
        VkPhysicalDeviceFeatures2 available{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
        available.pNext = &compression;
        GetPhysicalDeviceFeatures2(physical, &available);
        if (compression.imageCompressionControl) {
            compression.pNext = vk12.pNext;
            vk12.pNext = &compression;
            compressionProbe = true;
            extensions[ci.enabledExtensionCount++] = VK_EXT_IMAGE_COMPRESSION_CONTROL_EXTENSION_NAME;
        }
    }
    if (requestCompressionProbe) {
        if (auto* log = std::fopen("mafia2-vulkan-ubwc.log", "w")) {
            std::fprintf(log, "Compression query: %s; default lossless driver policy unchanged\\n",
                         compressionProbe ? "supported" : "unsupported");
            std::fclose(log);
        }
    }
#endif''')
    edit(p, '''    const auto local = [this](const char* name) { return GetDeviceProcAddr(device, name); };''',
            '''    const auto local = [this](const char* name) { return GetDeviceProcAddr(device, name); };
#ifdef VK_EXT_image_compression_control
    if (compressionProbe)
        queryCompression = reinterpret_cast<PFN_vkGetImageSubresourceLayout2EXT>(
            local("vkGetImageSubresourceLayout2EXT"));
#endif''')
    edit(p, '''        check(BindImageMemory(device, result.handle, result.memory, 0), "vkBindImageMemory");
        result.view = makeView(result.handle, format, aspect, levels, layers, 0, components);''',
            '''        check(BindImageMemory(device, result.handle, result.memory, 0), "vkBindImageMemory");
#ifdef VK_EXT_image_compression_control
        // Only inspect bounded attachment samples, never a per-draw query.
        if (queryCompression && compressionSamples < 32 &&
            (usage & (VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT))) {
            ++compressionSamples;
            VkImageCompressionPropertiesEXT props{VK_STRUCTURE_TYPE_IMAGE_COMPRESSION_PROPERTIES_EXT};
            props.imageCompressionFlags = static_cast<VkImageCompressionFlagsEXT>(0xffffffffu);
            VkImageSubresource2EXT sub{VK_STRUCTURE_TYPE_IMAGE_SUBRESOURCE_2_EXT};
            sub.imageSubresource.aspectMask = aspect & VK_IMAGE_ASPECT_DEPTH_BIT ?
                VK_IMAGE_ASPECT_DEPTH_BIT : (aspect & VK_IMAGE_ASPECT_STENCIL_BIT ?
                VK_IMAGE_ASPECT_STENCIL_BIT : VK_IMAGE_ASPECT_COLOR_BIT);
            VkSubresourceLayout2EXT layout{VK_STRUCTURE_TYPE_SUBRESOURCE_LAYOUT_2_EXT};
            layout.pNext = &props;
            queryCompression(device, result.handle, &sub, &layout);
            if (auto* log = std::fopen("mafia2-vulkan-ubwc.log", "a")) {
                const char* state = props.imageCompressionFlags == 0xffffffffu ? "unknown" :
                    (props.imageCompressionFlags & VK_IMAGE_COMPRESSION_DISABLED_EXT) ? "disabled" :
                    props.imageCompressionFlags == VK_IMAGE_COMPRESSION_DEFAULT_EXT ? "default compression" : "other";
                std::fprintf(log, "%ux%u format=%u flags=0x%x fixed_rate=0x%x %s\\n",
                    extent.width, extent.height, unsigned(format), unsigned(props.imageCompressionFlags),
                    unsigned(props.imageCompressionFixedRateFlags), state);
                std::fclose(log);
            }
        }
#endif
        result.view = makeView(result.handle, format, aspect, levels, layers, 0, components);''')
    # Re-evaluate the V30 fragment decision for a change in query state;
    # no stale pipeline reuse across the beginning/end of an occlusion query.
    edit(p, '''    const bool repeat = info.pipelineRevision && frame.pipelineRevision == info.pipelineRevision &&''',
            '''    const bool requestedShadeFragments = vk.needsFragmentShader(program.code.pixel, info.state, vk.renderColorAttachments);
    const bool repeat = frame.shadeFragments == requestedShadeFragments &&
                        info.pipelineRevision && frame.pipelineRevision == info.pipelineRevision &&''')
    edit(p, '''    const bool shadeFragments = repeat ? frame.shadeFragments :
        vk.needsFragmentShader(program.code.pixel, info.state, vk.renderColorAttachments);''',
            '''    const bool shadeFragments = requestedShadeFragments;''')
    p = root / "bridge.cpp"
    # A previous copy is reusable only when neither image is attached to
    # the current pass, no clear is pending, and the renderer's exact
    # source/destination revisions still agree. No broad V24 fast mode.
    edit(p, '''            if (exactFull && pass && !clears && !sameAttachment(dst, back.p) && from.handle && to.handle &&
                renderer->repeatedFullCopy(from.handle, to.handle)) {''',
            '''            const auto touchesCopy = [&](const auto& attachment) {
                if (!attachment.p) return false;
                const auto* image = surf(attachment.p)->image.get();
                return image == &from || image == &to;
            };
            const bool safeRepeatedCopy = !a && !b && &from != &to &&
                !from.cube && !to.cube && !from.back && !to.back &&
                from.info.Format == to.info.Format && from.info.Format != NullColor &&
                (from.info.Usage & D3DUSAGE_RENDERTARGET) && (to.info.Usage & D3DUSAGE_RENDERTARGET) &&
                from.info.Width == to.info.Width && from.info.Height == to.info.Height &&
                surf(src)->hasContents() && !pendingBackCopy.p;
            if (safeRepeatedCopy && pass && !clears && !coverage && !sameAttachment(dst, back.p) &&
                from.handle && to.handle &&
                !std::any_of(passTargets.begin(), passTargets.end(), touchesCopy) && !touchesCopy(passDepth) &&
                renderer->repeatedFullCopy(from.handle, to.handle)) {''')
    edit(p, "Mafia2 Vulkan V30 Bandwidth", "Mafia2 Vulkan V31 ThermalUBWC", 2)
    print("V31 renderer: optional driver compression query, query-safe fragment selection, exact copy-pass preservation")

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "host":
        host()
    elif len(sys.argv) == 3 and sys.argv[1] == "renderer":
        renderer(sys.argv[2])
    else:
        raise SystemExit("usage: thermal_ubwc.py host | renderer SOURCE_ROOT")
