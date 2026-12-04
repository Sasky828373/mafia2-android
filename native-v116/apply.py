#!/usr/bin/env python3
"""V116: exact uniform traffic reductions driven by V112 profiling."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V116 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    start=s.index("struct CachedUniformData {")
    end=s.index("\n};",start)
    record=s[start:end]
    record=edit(record,"    std::uint64_t generation = 0;","    std::uint64_t generation = 0;\n    std::uint32_t validBytes = 0;")
    s=s[:start]+record+s[end:]
    start=s.index("bool Renderer::Impl::reuseUniformData(")
    end=s.index("\nUniformBinding Renderer::Impl::uploadUniforms(",start)
    fn=s[start:end]
    fn=edit(fn,'''        auto* packed = shadow(replacementOffset);
        std::size_t uploadedBytes = code.uniformBytes;''','''        auto* packed = shadow(replacementOffset);
        std::size_t uploadedBytes = code.uniformBytes;
        const bool v116Delta=!options.graphicsReference &&
            replacement->layout!=&layout &&
            m2v116::canDelta(replacement->layout!=nullptr,
                !frame.crossFrameUniformShadow.empty() || frame.uploads.front().buffer.hostCached,
                replacement->validBytes,code.uniformBytes);''')
    fn=edit(fn,'''        if (replacement->layout == &layout &&
            code.uniformBytes >= 32 && code.uniformBytes < 256 &&''','''        if (v116Delta) {
            std::array<std::uint8_t,4096> next;
            packUniforms(code,registers,next.data());
            if(code.uniformBytes<256)
                uploadedBytes=m2v116::upload(memory+replacementOffset,packed,next.data(),code.uniformBytes);
            else if(!frame.crossFrameUniformShadow.empty())
                uploadedBytes=work::uploadRegisterDeltaV37(memory+replacementOffset,packed,next.data(),code.uniformBytes);
            else
                uploadedBytes=m2v106::uploadCached(memory+replacementOffset,next.data(),
                    code.uniformBytes,work::dirtyRegisters64);
        } else if (replacement->layout == &layout &&
            code.uniformBytes >= 32 && code.uniformBytes < 256 &&''')
    fn=edit(fn,'''        *replacement = {&layout, frame.uploadEpoch, fingerprint, number, ++frame.uniformCacheGeneration};''','''        *replacement = {&layout, frame.uploadEpoch, fingerprint, number, ++frame.uniformCacheGeneration,code.uniformBytes};''')
    # V111 diagnostics must classify the newly selected path, not label it full.
    fn=edit(fn,'''            if(sameLayout && sizeClass==1 && memoryClass!=2 && !options.graphicsReference) v111Path=2;''','''            if(v116Delta) v111Path=4;
            else if(sameLayout && sizeClass==1 && memoryClass!=2 && !options.graphicsReference) v111Path=2;''')
    fn=edit(fn,"v111Calls[4]{},v111Logical[4]{},v111Writes[4]{}","v111Calls[5]{},v111Logical[5]{},v111Writes[5]{}")
    fn=edit(fn,'{"shadow-V37","cached-V106","small-V107","full"}','{"shadow-V37","cached-V106","small-V107","full","cross-layout-V116"}')
    fn=edit(fn,"i<4;++i","i<5;++i",2)
    s=s[:start]+fn+s[end:]
    shutil.copyfile(HERE/"uniform_work.hpp",p.parent/"v116_uniform_work.hpp")
    p.write_text('#include "v116_uniform_work.hpp"\n'+s)
    p=root/"src/shader.cpp"
    s=p.read_text()
    start=s.index("bool uniformsMatch(")
    end=s.index("\nvoid packUniforms(",start)
    fn=s[start:end]
    fn=edit(fn,'''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};''','''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};
    if(!stage.literals.empty()){
        const auto match=m2v116::literalMatch(stage,banks,previous,MOJOSHADER_UNIFORM_BOOL);
        if(match!=m2v116::Match::unavailable)return match==m2v116::Match::equal;
    }''')
    s=s[:start]+fn+s[end:]
    # Pack normalized boolean vec4 in one write instead of memset then
    # overwriting the first component. Missing registers remain zero.
    s=edit(s,'''            std::memset(dst, 0, uniform.count * 16);
            const auto* src = static_cast<const std::uint8_t*>(bank.data);
            for (std::size_t j = 0; j != available; ++j) {
                std::uint32_t value;
                std::memcpy(&value, src + (uniform.first + j) * 4, 4);
                value = value != 0;
                std::memcpy(dst + j * 16, &value, 4);
            }''','''            const auto* src = static_cast<const std::uint8_t*>(bank.data);
            for (std::size_t j = 0; j != available; ++j) {
                std::uint32_t value;
                std::memcpy(&value, src + (uniform.first + j) * 4, 4);
                const std::uint32_t normalized[4]={value!=0?1u:0u,0,0,0};
                std::memcpy(dst+j*16,normalized,16);
            }
            if(available<uniform.count)
                std::memset(dst+available*16,0,(uniform.count-available)*16);''')
    p.write_text('#include "v116_uniform_work.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V115 PoolBudget","Mafia2 Vulkan V116 UniformWork",2))
    print("V116: exact completed-slot cross-layout uniform deltas; direct literal comparisons and single boolean writes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
