#!/usr/bin/env python3
"""V106: exact completed-slot uniform write reduction and single shader optimization sequence."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V106 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"cached_uniform.hpp",p.parent/"v106_cached_uniform.hpp")
    edit(p,'#include "v37_uniform_delta.hpp"','#include "v37_uniform_delta.hpp"\n#include "v106_cached_uniform.hpp"')
    # The original replacement loop excludes current-epoch slots. Keep
    # every existing fence/epoch check and apply only to host-cached memory.
    edit(p,'''            uploadedBytes = work::uploadRegisterDeltaV37(memory + replacementOffset, packed, next.data(), code.uniformBytes);
        } else {
            packUniforms(code, registers, packed);''','''            uploadedBytes = work::uploadRegisterDeltaV37(memory + replacementOffset, packed, next.data(), code.uniformBytes);
        } else if (replacement->layout == &layout &&
                   frame.crossFrameUniformShadow.empty() &&
                   frame.uploads.front().buffer.hostCached &&
                   code.uniformBytes >= 256 && code.uniformBytes <= 4096 &&
                   !options.graphicsReference) {
            std::array<std::uint8_t,4096> next;
            packUniforms(code,registers,next.data());
            uploadedBytes=m2v106::uploadCached(memory+replacementOffset,next.data(),
                code.uniformBytes,work::dirtyRegisters64);
        } else {
            packUniforms(code, registers, packed);''')
    # V19 already registers the pinned upstream recipe once. V93 appended
    # the identical recipe a second time and redundantly validated candidates.
    # Preserve the experimental size admission and separate cache policy.
    edit(p,'''        if (shaderProfile==work::ShaderProfileV93::performance) {
            // Preserve resources/spec constants and non-IO interface variables.
            // Append the pinned upstream recipe to the original optimizer;
            // the normal shader path is not changed.
            optimizer.RegisterPerformancePasses(true);
            spvOptimizerOptionsSetPreserveBindings(opts,true);
            spvOptimizerOptionsSetPreserveSpecConstants(opts,true);
        }
        bool optimizedSuccessfully = optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts);
        if (optimizedSuccessfully && shaderProfile==work::ShaderProfileV93::performance) {
            spvtools::SpirvTools validator(SPV_ENV_VULKAN_1_3);
            optimizedSuccessfully=validator.Validate(words);
        }''','''        // V19 already sets preserve_interface, bindings and spec constants.
        // Accepted candidates still pass the original validation below.
        const bool optimizedSuccessfully = optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts);''')
    # More exact shared module reuse before invoking any optimizer or driver.
    edit(p,'''    constexpr std::size_t Limit = 4 * 1024 * 1024;
    if (original.pNext''','''    constexpr std::size_t Limit = 8 * 1024 * 1024;
    if (original.pNext''')
    edit(p,"sharedShaderModules.size() < 2048","sharedShaderModules.size() < 4096")
    edit(root/"src/v93_shader_profile.hpp","mafia2-v93-performance-spirv.bin","mafia2-v106-performance-spirv.bin")
    edit(root/"bridge.cpp","Mafia2 Vulkan V105 FullQuality","Mafia2 Vulkan V106 BandwidthShader",2)
    print("V106: exact host-cached uniform deltas, no duplicate optimizer recipe, larger shared module cache")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
