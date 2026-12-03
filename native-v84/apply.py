#!/usr/bin/env python3
"""V84: separate shader performance experiment and avoid no-op cache copies."""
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
    p=root/"src/v43_shader_cache.hpp"
    shutil.copyfile(HERE/"policy.hpp",p.parent/"v84_policy.hpp")
    edit(p,"#include <vector>",'#include <vector>\n#include "v84_policy.hpp"')
    edit(p,"    const char* path;","    const char* path;\n    const bool performance;")
    edit(p,"    static bool valid(size_t a,size_t b) {","    bool valid(size_t a,size_t b) const {")
    edit(p,"return a>=5 && a<=MaxWords && (b==0 || (b>=5 && b<a));",
           "return a>=5 && a<=MaxWords && (b==0 || (b<=MaxWords && acceptShaderV84(a,b,performance)));")
    edit(p,"explicit NativeShaderCache(const char* filename):path(filename){}",
           "explicit NativeShaderCache(const char* filename,bool perf=false):path(filename),performance(perf){}")
    edit(p,"bool find(const uint32_t* input,size_t n,std::vector<uint32_t>& out) {",
           "bool find(const uint32_t* input,size_t n,std::vector<uint32_t>& out,bool* originalOnly=nullptr) {")
    edit(p,"                out=r.output.empty()?r.input:r.output;return true;",
           """                if(originalOnly) {
                    *originalOnly=r.output.empty();
                    if(*originalOnly){out.clear();return true;}
                }
                out=r.output.empty()?r.input:r.output;return true;""")
    p=root/"src/renderer.cpp"
    edit(p,'''#ifdef __ANDROID__
        static work::NativeShaderCache disk("mafia2-v43-native-spirv.bin");
        std::vector<std::uint32_t> cached;''','''        static const bool performanceShaderMode = [] {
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
            "mafia2-v84-performance-spirv.bin" : "mafia2-v43-native-spirv.bin",performanceShaderMode);
        std::vector<std::uint32_t> cached;
        bool originalOnly=false;''')
    edit(p,'''disk.find(original.pCode, original.codeSize / sizeof(std::uint32_t), cached)) {
            spvtools::SpirvTools validator(SPV_ENV_VULKAN_1_3);
            if (validator.Validate(cached)) {''','''disk.find(original.pCode, original.codeSize / sizeof(std::uint32_t), cached,&originalOnly)) {
            spvtools::SpirvTools validator(SPV_ENV_VULKAN_1_3);
            if (originalOnly) {
                // A previous successful optimizer decision selected the exact
                // input. Validate the original bytes without copying a vector.
                if (validator.Validate(original.pCode,original.codeSize/sizeof(std::uint32_t)) &&
                    CreateShaderModule(device,&original,nullptr,output)==VK_SUCCESS)
                    return VK_SUCCESS;
            } else if (validator.Validate(cached)) {''')
    edit(p,"optimizedSuccessfully && !words.empty() && words.size() < original.codeSize / sizeof(std::uint32_t)",
           "optimizedSuccessfully && work::acceptShaderV84(original.codeSize / sizeof(std::uint32_t),words.size(),performanceShaderMode)")
    edit(p,'''        if (optimizedSuccessfully && !words.empty() &&
            words.size() >= original.codeSize / sizeof(std::uint32_t) &&''',
           '''        if (optimizedSuccessfully && !words.empty() &&
            !work::acceptShaderV84(original.codeSize / sizeof(std::uint32_t),words.size(),performanceShaderMode) &&''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V83 NativeWork","Mafia2 Vulkan V84 ShaderWork",2)
    print("V84: optional bounded shader size relaxation; no-op cache avoids byte copy")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
