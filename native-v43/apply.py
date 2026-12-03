#!/usr/bin/env python3
"""V43: explicit native MMX/SSE integer operations and no-op shader cache."""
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
def host(root):
    # The generated sources include runtime_fp.h after runtime.h. Include
    # native replacements only in actual users, retaining the object cache
    # for untouched modules and all old helpers for non-ARM64 reference.
    names = re.findall(r"^#define (VP\w+) V43_", (HERE/"v43_neon.h").read_text(), re.M)
    if len(names)!=37: raise RuntimeError("Unexpected NEON remap count")
    calls=re.compile(r"\b(?:"+"|".join(names)+r")\(")
    total=0
    for module in ("all","physxcore","nxcooking","apex_release","apex_clothing",
                   "apex_destructible","apex_emitter","apex_iofx","apex_particles"):
        directory=root/"build/recomp"/module
        shutil.copyfile(HERE/"v43_neon.h",directory/"v43_neon.h")
        changed=0
        for f in directory.glob("part_*.c"):
            s=f.read_text()
            if not calls.search(s):continue
            edit(f,'#include "runtime_fp.h"','#include "runtime_fp.h"\n#define M2V43_REMAP 1\n#include "v43_neon.h"')
            changed+=1
        total+=changed
        print(f"V43 {module}: native NEON in {changed} generated chunks")
    if not total:raise RuntimeError("No matching guest SIMD calls found")
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"shader_cache.hpp",p.parent/"v43_shader_cache.hpp")
    edit(p,'#include "v41_shader_cache.hpp"','#include "v43_shader_cache.hpp"')
    edit(p,'"mafia2-v41-native-spirv.bin"','"mafia2-v43-native-spirv.bin"')
    edit(p,'''        if (optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts)
            && !words.empty() && words.size() < original.codeSize / sizeof(std::uint32_t)) {''',
         '''        const bool optimizedSuccessfully = optimizer.Run(original.pCode, original.codeSize / sizeof(std::uint32_t), &words, opts);
        if (optimizedSuccessfully && !words.empty() && words.size() < original.codeSize / sizeof(std::uint32_t)) {''')
    # Cache only successful optimization decisions for which the size
    # policy deliberately selected the original. Never negative-cache a
    # driver error or an invalid optimized shader.
    edit(p,'''    } catch (const std::exception&) {
        // Optimization is optional; the original translated module is valid.''',
         '''#ifdef __ANDROID__
        if (optimizedSuccessfully && !words.empty() &&
            words.size() >= original.codeSize / sizeof(std::uint32_t) &&
            !original.pNext && !original.flags && original.pCode &&
            original.codeSize % sizeof(std::uint32_t) == 0) {
            const auto result=CreateShaderModule(device, &original, nullptr, output);
            if (result==VK_SUCCESS) {
                try { disk.put(original.pCode, original.codeSize / sizeof(std::uint32_t), {}); }
                catch (const std::exception&) {}
            }
            return result;
        }
#endif
    } catch (const std::exception&) {
        // Optimization is optional; the original translated module is valid.''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V42 NativeChecksum","Mafia2 Vulkan V43 NativeSIMD",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
