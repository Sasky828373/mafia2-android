#!/usr/bin/env python3
"""V41: broaden native physics comparisons, native DEFLATE ring matches, SPIR-V reuse."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(path,old,new,n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))
def decoder(p):
    edit(p,'''struct Result {
    Cursor cursor;''','''struct Window {
    const std::uint8_t* data = nullptr;
    unsigned size = 0, have = 0, write = 0;
    bool valid() const {
        return data && size && size <= 32768 && have <= size && write < size;
    }
};
inline bool copyWindowMatch(std::uint8_t* out, unsigned distance, unsigned length,
                            std::size_t history, Window window) {
    if (distance <= history) {
        copyMatch(out,distance,length);
        return true;
    }
    const auto need=distance-history;
    if (!window.valid() || need > window.have) return false;
    const unsigned prefix=static_cast<unsigned>(std::min<std::size_t>(need,length));
    const auto at=(window.write+window.size-static_cast<unsigned>(need))%window.size;
    const auto first=std::min(prefix,window.size-at);
    std::memcpy(out,window.data+at,first);
    if (first<prefix) std::memcpy(out+first,window.data,prefix-first);
    if (prefix<length) copyMatch(out+prefix,distance,length-prefix);
    return true;
}
struct Result {
    Cursor cursor;''')
    edit(p,'''const std::uint8_t* dists, unsigned db, unsigned dmax) {''',
         '''const std::uint8_t* dists, unsigned db, unsigned dmax, Window window = {}) {''')
    edit(p,'''        if (!distance || distance>32768 || distance>dmax ||
            distance>history+produced) {
            c=saved; stop=Stop::fallback; break;
        }
        copyMatch(out+produced,distance,length);''','''        if (!distance || distance>32768 || distance>dmax ||
            !copyWindowMatch(out+produced,distance,length,history+produced,window)) {
            c=saved; stop=Stop::fallback; break;
        }''')
def renderer(root):
    decoder(root/"tests/v35_inflate.hpp")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"shader_cache.hpp",p.parent/"v41_shader_cache.hpp")
    edit(p,'#include <spirv-tools/optimizer.hpp>','#include <spirv-tools/optimizer.hpp>\n#include "v41_shader_cache.hpp"')
    edit(p,'''        spvtools::Optimizer optimizer(SPV_ENV_VULKAN_1_3);''','''        // Exact input SPIR-V and a bounded on-disk cache. All cached outputs
        // still pass SPIR-V validation and Vulkan module creation.
#ifdef __ANDROID__
        static work::NativeShaderCache disk("mafia2-v41-native-spirv.bin");
        std::vector<std::uint32_t> cached;
        if (!original.pNext && !original.flags && original.pCode &&
            disk.find(original.pCode, original.codeSize / sizeof(std::uint32_t), cached)) {
            spvtools::SpirvTools validator(SPV_ENV_VULKAN_1_3);
            if (validator.Validate(cached)) {
                auto module=original;
                module.pCode=cached.data();
                module.codeSize=cached.size()*sizeof(std::uint32_t);
                if (CreateShaderModule(device,&module,nullptr,output)==VK_SUCCESS)
                    return VK_SUCCESS;
            }
        }
#endif
        spvtools::Optimizer optimizer(SPV_ENV_VULKAN_1_3);''')
    edit(p,'''                if (CreateShaderModule(device, &optimized, nullptr, output) == VK_SUCCESS)
                    return VK_SUCCESS;''','''                if (CreateShaderModule(device, &optimized, nullptr, output) == VK_SUCCESS) {
#ifdef __ANDROID__
                    if (!original.pNext && !original.flags) {
                        try { disk.put(original.pCode, original.codeSize / sizeof(std::uint32_t), words); }
                        catch (const std::exception&) {}
                    }
#endif
                    return VK_SUCCESS;
                }''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V40 NativeMath","Mafia2 Vulkan V41 NativePaths",2)
def host(root):
    decoder(root/"src/native/m2_inflate35.h")
    p=root/"src/native/m2_imports.cpp"
    edit(p,'''    auto r=m2inflate35::run({native::Ptr<const uint8_t>(in),availIn,hold,bits},''','''    m2inflate35::Window window{};
    const uint32_t wsize=R32(state+0x28), whave=R32(state+0x2c);
    const uint32_t write=R32(state+0x30), waddr=R32(state+0x34);
    if (waddr && wsize && wsize<=32768 && whave<=wsize && write<wsize &&
        uint64_t(waddr)+wsize<=UINT32_MAX && !overlap(out,availOut,waddr,wsize))
        window={native::Ptr<const uint8_t>(waddr),wsize,whave,write};
    auto r=m2inflate35::run({native::Ptr<const uint8_t>(in),availIn,hold,bits},''')
    edit(p,'''native::Ptr<const uint8_t>(dists),db,dmax);''','''native::Ptr<const uint8_t>(dists),db,dmax,window);''')
    # Preserve the default V40 path and extend the same verified helper to
    # every generated physics chunk that actually calls the old helpers.
    # Only affected chunks are rebuilt, no changes to solver algorithms.
    modules=("physxcore","nxcooking","apex_release","apex_clothing",
             "apex_destructible","apex_emitter","apex_iofx","apex_particles")
    for module in modules:
        directory=root/"build/recomp"/module
        for name in ("v40_fp.h","v40_x87.h"):
            shutil.copyfile(HERE.parent/"native-v40"/name,directory/name)
        changed=0
        for f in directory.glob("part_*.c"):
            s=f.read_text()
            if '#include "v40_x87.h"' in s or not re.search(r"\bX87Compare(?:Status|FlagsL?)\(",s):
                continue
            edit(f,'#include "runtime_fp.h"','#include "runtime_fp.h"\n#include "v40_x87.h"')
            changed+=1
        print(f"V41 {module}: {changed} additional native compare chunks")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
