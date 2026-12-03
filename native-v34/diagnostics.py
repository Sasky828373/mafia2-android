#!/usr/bin/env python3
"""V34 opt-in diagnostic capture. No changes to normal rendering policy."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def host():
    p="src/native/profiler.cpp"
    edit(p,'''    if (!SettingInt("cpu_profile", 0)) return;''','''    bool fullDiagnostic = false;
#ifdef __ANDROID__
    if (FILE* marker = std::fopen("mafia2-vulkan-diagnostic-full.enable", "rb")) {
        std::fclose(marker);
        fullDiagnostic = true;
    }
#endif
    if (!fullDiagnostic && !SettingInt("cpu_profile", 0)) return;''')
    print("V34 host: opt-in full diagnostics also starts the existing CPU sampler")

def renderer(root):
    root=Path(root)
    p=root/"include/m2vk.hpp"
    edit(p,'''    VkFormat depthFormat;
    double milliseconds;
};''','''    VkFormat depthFormat;
    double milliseconds;
    // Observations are collected only on timestamp-sampled passes.
    std::uint64_t colorId = 0, depthId = 0, inputIndices = 0, inputVertices = 0;
    std::uint64_t geometryBytes = 0, uniformBytes = 0, textureBytes = 0;
    std::uint64_t descriptorBinds = 0, descriptorWrites = 0;
    std::uint32_t colorFormat = 0, colorWrites = 0, skippedStores = 0;
    std::uint32_t attempts = 0, uniquePrograms = 0, queryDraws = 0;
    std::array<std::uint32_t, 4> topPrograms{}, topProgramDraws{};
};''')
    p=root/"src/renderer.cpp"
    edit(p,'''    bool earlySubmitted = false, measuringPass = false;''','''    bool earlySubmitted = false, measuringPass = false;
    std::unordered_map<std::uint32_t, std::uint32_t> diagnosticPrograms;''')
    edit(p,'''        vk.passStartDraws = vk.counters.draws;
    }
    vk.CmdBeginRendering''','''        vk.passStartDraws = vk.counters.draws;
        vk.diagnosticPrograms.clear();
        auto& detail = frame.timedPasses.back();
        detail.colorId = pass.backbuffer ? 0 : pass.outputs[0].target;
        detail.depthId = pass.depthTarget;
        detail.colorFormat = static_cast<std::uint32_t>(pass.backbuffer ? vk.colorFormat :
            (vk.renderTargets[0] ? vk.renderTargets[0]->format : VK_FORMAT_UNDEFINED));
        detail.skippedStores = pass.skipColorStoreMask | (pass.skipDepthStore ? 16u : 0u) |
            (pass.skipStencilStore ? 32u : 0u) | (pass.readOnlyDepth ? 64u : 0u);
        detail.geometryBytes = vk.counters.geometryBytes;
        detail.uniformBytes = vk.counters.uniformBytes;
        detail.textureBytes = vk.counters.textureBytes;
        detail.descriptorBinds = vk.counters.descriptorBindCalls;
        detail.descriptorWrites = vk.counters.descriptorWrites;
    }
    vk.CmdBeginRendering''')
    edit(p,'''    if (vk.appendIndexed(program, info)) return;
    vk.flushIndexed();''','''    if (vk.measuringPass) {
        auto& detail = vk.current->timedPasses.back();
        ++detail.attempts;
        detail.inputIndices += std::uint64_t(info.indexCount) * info.instanceCount;
        detail.inputVertices += std::uint64_t(info.vertexCount) * info.instanceCount;
        detail.queryDraws += vk.queryActive;
        ++vk.diagnosticPrograms[static_cast<std::uint32_t>(info.program)];
    }
    if (vk.appendIndexed(program, info)) return;
    vk.flushIndexed();''')
    edit(p,'''        frame.timedPasses.back().draws = static_cast<std::uint32_t>(vk.counters.draws - vk.passStartDraws);''','''        auto& detail = frame.timedPasses.back();
        detail.draws = static_cast<std::uint32_t>(vk.counters.draws - vk.passStartDraws);
        detail.colorWrites = vk.renderWrittenColors;
        detail.geometryBytes = vk.counters.geometryBytes - detail.geometryBytes;
        detail.uniformBytes = vk.counters.uniformBytes - detail.uniformBytes;
        detail.textureBytes = vk.counters.textureBytes - detail.textureBytes;
        detail.descriptorBinds = vk.counters.descriptorBindCalls - detail.descriptorBinds;
        detail.descriptorWrites = vk.counters.descriptorWrites - detail.descriptorWrites;
        detail.uniquePrograms = static_cast<std::uint32_t>(vk.diagnosticPrograms.size());
        for (const auto& entry : vk.diagnosticPrograms) {
            for (std::size_t i = 0; i < detail.topPrograms.size(); ++i) {
                if (entry.second < detail.topProgramDraws[i] ||
                    (entry.second == detail.topProgramDraws[i] && entry.first >= detail.topPrograms[i]))
                    continue;
                for (std::size_t j = detail.topPrograms.size() - 1; j > i; --j) {
                    detail.topPrograms[j] = detail.topPrograms[j-1];
                    detail.topProgramDraws[j] = detail.topProgramDraws[j-1];
                }
                detail.topPrograms[i] = entry.first;
                detail.topProgramDraws[i] = entry.second;
                break;
            }
        }''')
    p=root/"bridge.cpp"
    edit(p,'''            sustainDiagnostics = gameMarker("mafia2-vulkan-diagnostics.enable") ||''','''            sustainDiagnostics = gameMarker("mafia2-vulkan-diagnostic-full.enable") ||
                 gameMarker("mafia2-vulkan-diagnostics.enable") ||''')
    edit(p,'''            if (gameMarker("mafia2-vulkan-profile.enable") || std::getenv("MAFIA2RE_VULKAN_PROFILE"))''','''            if (gameMarker("mafia2-vulkan-diagnostic-full.enable") ||
                gameMarker("mafia2-vulkan-profile.enable") || std::getenv("MAFIA2RE_VULKAN_PROFILE"))''')
    edit(p,'''        for (const auto& pass : passes)
            std::fprintf(profile.get(), "pass,%llu,%u,%u,%u,%u,%u,%u,%.3f\\n",
                integer(pass.frame), pass.index, pass.extent.width, pass.extent.height,
                pass.draws, pass.colorTargets, unsigned(pass.depthFormat), pass.milliseconds);''','''        for (const auto& pass : passes) {
            std::fprintf(profile.get(), "pass,%llu,%u,%u,%u,%u,%u,%u,%.3f\\n",
                integer(pass.frame), pass.index, pass.extent.width, pass.extent.height,
                pass.draws, pass.colorTargets, unsigned(pass.depthFormat), pass.milliseconds);
            std::fprintf(profile.get(),
                "passdetail,%llu,%u,%.3f,%llu,%llu,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u\\n",
                integer(pass.frame), pass.index, pass.milliseconds, integer(pass.colorId), integer(pass.depthId),
                pass.colorFormat, pass.colorWrites, pass.skippedStores, pass.attempts, pass.uniquePrograms,
                pass.queryDraws, integer(pass.inputIndices), integer(pass.inputVertices),
                integer(pass.geometryBytes), integer(pass.uniformBytes), integer(pass.textureBytes),
                integer(pass.descriptorBinds), integer(pass.descriptorWrites),
                pass.topPrograms[0], pass.topProgramDraws[0], pass.topPrograms[1], pass.topProgramDraws[1],
                pass.topPrograms[2], pass.topProgramDraws[2], pass.topPrograms[3], pass.topProgramDraws[3]);
        }''')
    edit(p,'''             std::fflush(profile.get());'''.lstrip(),'''std::fflush(profile.get());''',n=1) if False else None
    # Match the header independently of indentation.
    edit(p,'''# pass,id,index,width,height,draws,color_slots,depth_vkformat,gpu_ms (sampled, may overlap)\\n"''','''# pass,id,index,width,height,draws,color_slots,depth_vkformat,gpu_ms (sampled, may overlap)\\n"
                        "# passdetail,id,index,gpu_ms,color_id,depth_id,color_format,color_write_mask,store_flags,draw_attempts,unique_programs,query_draws,input_indices,input_vertices,geometry_bytes,uniform_bytes,texture_bytes,descriptor_binds,descriptor_writes,program1,draws1,program2,draws2,program3,draws3,program4,draws4\\n"''')
    # Reference run: isolate recent store and masked-depth optimizations.
    edit(p,'''            exactTileStores = !legacy && !gameMarker("mafia2-vulkan-v33-reference-stores.enable");''','''            const bool diagnosticReference = gameMarker("mafia2-vulkan-diagnostic-reference.enable");
            if (diagnosticReference) {
                setenv("MAFIA2RE_VULKAN_NO_MASKED_DEPTH", "1", 1);
                o.reuseUniformsAcrossFrames = false;
            }
            exactTileStores = !legacy && !diagnosticReference &&
                !gameMarker("mafia2-vulkan-v33-reference-stores.enable");''')
    edit(p,'''            if (safeRepeatedCopy && pass && !clears && !coverage && !sameAttachment(dst, back.p) &&''','''            if (safeRepeatedCopy && pass && !clears && !coverage && !sameAttachment(dst, back.p) &&''') if False else None
    edit(p,"Mafia2 Vulkan V33 TileWork","Mafia2 Vulkan V34 DeepDiagnostics",2)
    print("V34: sampled per-pass program frequencies, attachment IDs, upload and descriptor cost; opt-in full/reference modes")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: diagnostics.py host | renderer SOURCE_ROOT")
