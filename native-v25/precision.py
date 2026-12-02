#!/usr/bin/env python3
"""V25: restore rendering correctness, eliminate useless native prewarming,
and isolate performance regressions with individually selectable profiles."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    actual=s.count(old)
    if actual!=n:
        raise RuntimeError(f"{p}: expected {n}, found {actual}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/d3d9.cpp"
    # The native renderer links programs lazily on draws. Creating and
    # immediately releasing 6000 D3D shader wrappers cannot prewarm pipelines.
    edit(p, "    ShaderPrewarmStep(Host<IDirect3DDevice9>(Arg(c, 0)));",
         '    static const bool catalogue = SettingInt("legacy_shader_catalogue", 0) != 0;\n    if (catalogue) ShaderPrewarmStep(Host<IDirect3DDevice9>(Arg(c, 0)));')
    # Preserve the game-requested reflection update frequency and all shaders.
    edit(p, '    static const int n = SettingInt("env_faces_per_frame", 1);',
         '    static const int n = SettingInt("v25_env_faces_per_frame", 6);')
    edit(p, '    static const bool on = SettingInt("skip_depth_ps", 1) != 0;',
         '    static const bool on = SettingInt("v25_debug_skip_depth_ps", 0) != 0;')
    edit(p, '    static const bool on = SettingInt("skip_occlusion_pass", 1) != 0;',
         '    static const bool on = SettingInt("v25_debug_skip_occlusion_pass", 0) != 0;')
    # The normal shadow cache already decides whether a map needs an update.
    # Do not maintain a growing set of released pointer identities or build
    # diagnostic strings in the hot path when shadow skipping is disabled.
    edit(p,'''        const uint32_t seq = g_shadow_seq++;
        if (++g_shadow_binds[s] > 1) g_shadow_shared.insert(s);
        static const int near_maps = SettingInt("shadow_near_maps", 1);
        const int every = ShadowFarEvery();
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        g_ds_shadow_skip = every > 1 && int(seq) >= near_maps && !g_shadow_shared.count(s) &&
                           (frame + seq) % uint64_t(every) != 0;
        if (frame % 600 == 0) {''','''        const int every = ShadowFarEvery();
        if (every > 1 || PerfStatsOn()) {
            const uint32_t seq = g_shadow_seq++;
            if (++g_shadow_binds[s] > 1) g_shadow_shared.insert(s);
            static const int near_maps = SettingInt("shadow_near_maps", 1);
            const uint64_t frame = g_frames.load(std::memory_order_relaxed);
            g_ds_shadow_skip = every > 1 && int(seq) >= near_maps && !g_shadow_shared.count(s) &&
                               (frame + seq) % uint64_t(every) != 0;
        if (PerfStatsOn() && frame % 600 == 0) {''')
    edit(p,'''            g_shadow_order += b;
        }
    }
    RtClassify();''','''            g_shadow_order += b;
        }
        }
    }
    RtClassify();''')
    # When all six faces are rendered, no GetContainer/AddRef/Release
    # or map update is needed to classify a draw for face skipping.
    edit(p,'''    g_rt_is_env = IsCubeFace(s, &cube);
    g_rt_env_skip = false;''','''    g_rt_is_env = EnvFacesPerFrame() < 6 && IsCubeFace(s, &cube);
    g_rt_env_skip = false;''')
    print("V25 host: restore complete reflection and shader rendering, remove legacy catalogue prewarm and shadow-tracking overhead")

def renderer(root):
    root=Path(root); p=root/"bridge.cpp"
    # Keep a reversible reference path. These switches only remove
    # optimizations, not effects or resolution. The old fast path is
    # available for a controlled comparison with the same save/driver.
    edit(p,'''        o.validation = std::getenv("MAFIA2RE_VULKAN_VALIDATION") != nullptr;''','''#if defined(__ANDROID__)
        if (o.androidWindow) {
            const bool legacy = gameMarker("mafia2-vulkan-v24-fast.enable");
            if (!legacy) {
                o.batchAdjacentIndexedDraws = false;
                o.earlyCutoutTests = false;
                o.earlyOpaqueDepth = false;
                o.discardFullOverwrite = false;
                o.omitUnusedColorLoads = false;
                o.specializeDepthVertexShaders = false;
                o.omitUnusedFragmentShaders = false;
                useReadOnlyDepth = false;
                workReduction = false;
            }
            if (gameMarker("mafia2-vulkan-reference-uniforms.enable"))
                o.reuseUniformsAcrossFrames = false;
            logError("V25 correctness", legacy ? "V24 fast-path comparison" : "strict shader, draw and attachment semantics");
        }
#endif
        o.validation = std::getenv("MAFIA2RE_VULKAN_VALIDATION") != nullptr;''')
    # Attachment omission was not controlled by the original workReduction
    # flag. Reference mode must preserve all bound non-null attachments.
    edit(p,'''            if (sameExtent) {
                for (auto bits = colorAttachments & ~colorsNeeded;''','''            if (sameExtent && workReduction) {
                for (auto bits = colorAttachments & ~colorsNeeded;''')
    edit(p,'''                p.withStencil = !packedStencil || !p.keepStencil || stencilNeeded || !retryReady(main.stencilRetries[target->face]);''','''                p.withStencil = !workReduction || !packedStencil || !p.keepStencil ||
                    stencilNeeded || !retryReady(main.stencilRetries[target->face]);''')
    # Native prewarm replacement: reuse the existing driver pipeline cache;
    # strict and fast paths get separate files, so diagnostic runs cannot
    # overwrite the working cache with a different set of pipeline variants.
    edit(p,'''        o.pipelineCachePath = "mafia2-vulkan-pipelines-v1.bin";''','''        o.pipelineCachePath = gameMarker("mafia2-vulkan-v24-fast.enable")
            ? "mafia2-vulkan-pipelines-v1.bin" : "mafia2-vulkan-pipelines-v25.bin";''')
    edit(p,"Mafia2 Vulkan V24 SharedGeometry Correctness","Mafia2 Vulkan V25 Precision",2)
    print("V25 renderer: strict reference default, reversible V24 renderer fast path, separate pipeline caches")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: precision.py host | renderer SOURCE_ROOT")
