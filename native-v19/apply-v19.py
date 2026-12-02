#!/usr/bin/env python3
"""Apply V19 changes to the exact V18 source archive."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(p, old, new, n=1):
    f=root/p
    s=f.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:80]}")
    f.write_text(s.replace(old,new))
r="src/renderer.cpp"
replace(r,'#include "vk_functions.hpp"','#include "vk_functions.hpp"\n#include <spirv-tools/optimizer.hpp>')
replace(r,'    VkShaderModule reducedVertexModule(','''    VkResult createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output);
    VkShaderModule reducedVertexModule(''')
replace(r,'VkShaderModule Renderer::Impl::reducedVertexModule(','''// Optimize final modules only: all custom clip, coverage and alpha patches have
// already run, so the bridge retains the original shader reflection/layout.
VkResult Renderer::Impl::createOptimizedShader(const VkShaderModuleCreateInfo& original, VkShaderModule* output) {
    try {
        spvtools::Optimizer optimizer(SPV_ENV_VULKAN_1_3);
        optimizer.RegisterPerformancePasses(true);
        spvtools::OptimizerOptions opts;
        opts.set_preserve_bindings(true);
        opts.set_preserve_spec_constants(true);
        std::vector<std::uint32_t> words;
        if (optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts)
            && !words.empty() && words.size() < original.codeSize / sizeof(std::uint32_t)) {
            spvtools::SpirvTools validator(SPV_ENV_VULKAN_1_3);
            if (validator.Validate(words)) {
                auto optimized = original;
                optimized.pCode = words.data();
                optimized.codeSize = words.size() * sizeof(std::uint32_t);
                if (CreateShaderModule(device, &optimized, nullptr, output) == VK_SUCCESS)
                    return VK_SUCCESS;
            }
        }
    } catch (const std::exception&) {
        // Optimization is optional; the original translated module is valid.
    }
    return CreateShaderModule(device, &original, nullptr, output);
}

VkShaderModule Renderer::Impl::reducedVertexModule(''')
replace(r,'CreateShaderModule(device, &shader, nullptr, &program.shaders[i])','createOptimizedShader(shader, &program.shaders[i])')
replace(r,'CreateShaderModule(device, &module, nullptr, &fresh)','createOptimizedShader(module, &fresh)')
replace(r,'CreateShaderModule(device, &module, nullptr, &entry->second)','createOptimizedShader(module, &entry->second)')
replace(r,'CreateShaderModule(device, &module, nullptr, &shader)','createOptimizedShader(module, &shader)')
# Cache comparisons use ordinary CPU RAM on write-combined mappings.
replace(r,'    std::vector<CachedUniformData> crossFrameUniforms;','    std::vector<CachedUniformData> crossFrameUniforms;\n    std::vector<std::uint8_t> crossFrameUniformShadow;')
replace(r,'            frame.crossFrameUniforms.resize(UniformCacheSlots);','''            frame.crossFrameUniforms.resize(UniformCacheSlots);
            if (!frame.uploads[0].buffer.hostCached)
                frame.crossFrameUniformShadow.resize(UniformCacheBytes);''')
replace(r,'        auto* const memory = static_cast<std::uint8_t*>(frame.uploads.front().buffer.mapped);','''        auto* const memory = static_cast<std::uint8_t*>(frame.uploads.front().buffer.mapped);
        const auto shadow = [&](std::uint32_t offset) {
            return frame.crossFrameUniformShadow.empty() ? memory + offset :
                frame.crossFrameUniformShadow.data() + (offset - frame.uniformCacheBase);
        };''')
replace(r,'uniformsMatch(code, registers, memory + offset)','uniformsMatch(code, registers, shadow(offset))')
replace(r,'        packUniforms(code, registers, memory + replacementOffset);','''        auto* packed = shadow(replacementOffset);
        packUniforms(code, registers, packed);
        if (!frame.crossFrameUniformShadow.empty())
            std::memcpy(memory + replacementOffset, packed, code.uniformBytes);''')
replace(r,'            const auto* previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped);','''            // Do not read uncached GPU memory; cross-frame cache has a CPU shadow.
            if (!frame.uploads[candidate.page].buffer.hostCached) continue;
            const auto* previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped);''')
replace(r,'    if (cached)\n        *cached = {&layout, frame.uploadEpoch, fingerprint, result.offset, result.page};','    if (cached && frame.uploads[result.page].buffer.hostCached)\n        *cached = {&layout, frame.uploadEpoch, fingerprint, result.offset, result.page};')
# Avoid an entire deferred back-buffer copy when an upcoming full color clear overwrites it.
replace("bridge.cpp",'''            materializeBackCopy();
            const std::array<float, 4> value{float((c >> 16) & 255) / 255, float((c >> 8) & 255) / 255,''','''            const auto& clearTarget = surf(targets[0].p)->image->info;
            const bool fullOverwrite = !pass && !clears && (flags & D3DCLEAR_TARGET) &&
                sameAttachment(targets[0].p, back.p) && !vp.X && !vp.Y &&
                vp.Width == clearTarget.Width && vp.Height == clearTarget.Height &&
                (!count || (count == 1 && rects[0].x1 <= 0 && rects[0].y1 <= 0 &&
                    rects[0].x2 >= static_cast<LONG>(clearTarget.Width) &&
                    rects[0].y2 >= static_cast<LONG>(clearTarget.Height)));
            if (pendingBackCopy.p && fullOverwrite) {
                pendingBackCopy.set(nullptr);
                ++overwrittenClears;
            } else {
                materializeBackCopy();
            }
            const std::array<float, 4> value{float((c >> 16) & 255) / 255, float((c >> 8) & 255) / 255,''')
replace("bridge.cpp","Mafia2 Vulkan ProUBWC V18 Ultra120","Mafia2 Vulkan ProUBWC V19 ShaderWork",2)
# Cross-TU optimization, without fast-math. Static optimizer is linked into both binaries.
with (root/"Makefile").open("a") as f:
    f.write("""
ifneq ($(SPIRV_OPT_ROOT),)
override CPPFLAGS += -isystem $(SPIRV_OPT_ROOT)/include
override CXXFLAGS += -flto=thin
override CFLAGS += -flto=thin
override LDFLAGS += -flto=thin
override LDLIBS += $(SPIRV_OPT_BUILD)/source/opt/libSPIRV-Tools-opt.a $(SPIRV_OPT_BUILD)/source/libSPIRV-Tools.a
endif
""")
replace("build-android-bridge.sh",'-std=c++17 -O2 -fPIC','-std=c++17 -O3 -flto=thin -fPIC')
replace("build-android-bridge.sh",'"$SDL_ANDROID_LIB" \\\n    -landroid','"$SDL_ANDROID_LIB" \\\n    "$SPIRV_OPT_BUILD/source/opt/libSPIRV-Tools-opt.a" "$SPIRV_OPT_BUILD/source/libSPIRV-Tools.a" \\\n    -landroid')
print("V19 source transformations applied.")
