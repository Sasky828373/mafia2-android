#!/usr/bin/env python3
"""V132: batch exact float register block metadata updates."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V132 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"bridge.cpp"
    s=p.read_text()
    a=s.index("struct ShaderRegisters {")
    b=s.index("    template <unsigned Width, class T, std::size_t N>\n    HRESULT get(",a)
    block=s[a:b]
    for proof in ("if (!size || (count > 1 && !std::memcmp(destination, values, size)))",
                  "blocks.floatBlocks[block] = revision;",
                  "blocks.floatBlockValues[block] ^= blocks.floatValues[registerIndex] ^ tag;",
                  "registerRevisions[registerIndex] = revision;"):
        if proof not in block:raise RuntimeError("V132 missing register contract: "+proof)
    # Large writes benefit from one publication per changed block.
    # Preserve the tuned original small-write and nonfloat branches.
    block=edit(block,'''        bool changed = false;
        for (UINT i = 0; i != count; ++i) {''','''        if constexpr (registers == m2vk::RegisterRevisions::FloatCount) {
            if (count >= 8) {
                m2v132::updateFloat(destination,values,start,count,revision,blocks,registerRevisions);
                return D3D_OK;
            }
        }
        bool changed = false;
        for (UINT i = 0; i != count; ++i) {''')
    s=s[:a]+block+s[b:]
    shutil.copyfile(HERE/"register_update.hpp",root/"src/v132_register_update.hpp")
    p.write_text('#include "src/v132_register_update.hpp"\n'+edit(s,"Mafia2 Vulkan V131 UniformPlan","Mafia2 Vulkan V132 RegisterBlocks",2))
    print("V132: exact grouped float register updates for writes of 8 or more registers; small writes unchanged")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
