#!/usr/bin/env python3
"""V107: small uniform register deltas and parallel in-memory shader hashing."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V107 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v107_work.hpp")
    edit(p,'#include "v106_cached_uniform.hpp"','#include "v106_cached_uniform.hpp"\n#include "v107_work.hpp"')
    # Match the existing retired same-layout slot. Never read WC memory.
    edit(p,'''        if (replacement->layout == &layout && !frame.crossFrameUniformShadow.empty() &&
            code.uniformBytes >= 256 && code.uniformBytes <= 4096) {''','''        if (replacement->layout == &layout &&
            code.uniformBytes >= 32 && code.uniformBytes < 256 &&
            (!frame.crossFrameUniformShadow.empty() || frame.uploads.front().buffer.hostCached) &&
            !options.graphicsReference) {
            std::array<std::uint8_t,256> next;
            packUniforms(code,registers,next.data());
            uploadedBytes=m2v107::uploadSmall(memory+replacementOffset,packed,next.data(),code.uniformBytes);
        } else if (replacement->layout == &layout && !frame.crossFrameUniformShadow.empty() &&
            code.uniformBytes >= 256 && code.uniformBytes <= 4096) {''')
    edit(p,'''    std::uint64_t key = 14695981039346656037ull;
    for (std::size_t i = 0; i != count; ++i)
        key = (key ^ original.pCode[i]) * 1099511628211ull;''',
         '''    const auto key=m2v107::shaderHash(original.pCode,count);''')
    p=root/"bridge.cpp"
    edit(p,'#include "src/v94_work.hpp"','#include "src/v94_work.hpp"\n#include "src/v107_work.hpp"')
    edit(p,'''    std::uint64_t hash = 14695981039346656037ull;
    for (const auto word : words)
        hash = (hash ^ word) * 1099511628211ull;''',
         '''    const auto hash=m2v107::shaderHash(words.data(),words.size());''')
    edit(p,"Mafia2 Vulkan V106 BandwidthShader","Mafia2 Vulkan V107 RenderWork",2)
    print("V107: exact small uniform delta, four-lane shader lookup hashes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
