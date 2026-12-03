#!/usr/bin/env python3
"""V93: isolated Khronos performance pass sequence."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"profile.hpp",p.parent/"v93_shader_profile.hpp")
    edit(p,'#include "v43_shader_cache.hpp"','#include "v43_shader_cache.hpp"\n#include "v93_shader_profile.hpp"')
    edit(p,'''        static const bool performanceShaderMode = [] {
#ifdef __ANDROID__
            if (auto* marker=std::fopen("mafia2-vulkan-v84-performance-shaders.enable","rb")) {
                std::fclose(marker);
                return true;
            }
#endif
            return false;
        }();
#ifdef __ANDROID__
        static work::NativeShaderCache disk(performanceShaderMode ?
            "mafia2-v84-performance-spirv.bin" : "mafia2-v43-native-spirv.bin",performanceShaderMode);''','''        static const auto shaderProfile = [] {
#ifdef __ANDROID__
            const auto marker=[](const char* path) {
                if(auto* f=std::fopen(path,"rb")){std::fclose(f);return true;}
                return false;
            };
            return work::selectShaderProfileV93(
                marker("mafia2-gfx-reference.enable"),
                marker("mafia2-vulkan-v84-performance-shaders.enable"),
                marker("mafia2-vulkan-v93-performance-passes.enable"));
#else
            return work::ShaderProfileV93::reference;
#endif
        }();
        const bool performanceShaderMode=shaderProfile!=work::ShaderProfileV93::reference;
#ifdef __ANDROID__
        static work::NativeShaderCache disk(work::shaderCacheV93(shaderProfile),performanceShaderMode);''')
    edit(p,'''        const bool optimizedSuccessfully = optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts);''','''        if (shaderProfile==work::ShaderProfileV93::performance) {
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
        }''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V92 UniformBandwidth","Mafia2 Vulkan V93 ShaderPerformance",2)
    print("V93: opt-in upstream performance passes, independent cache, resource preservation and validation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
