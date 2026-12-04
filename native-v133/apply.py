#!/usr/bin/env python3
"""V133: stop exact uniform revision scans at proven maxima."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V133 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/shader.hpp"
    s=p.read_text()
    s=edit(s,"std::uint64_t uniformRevision(const ShaderStage& stage, const RegisterRevisions& blocks);",
        """std::uint64_t uniformRevision(const ShaderStage& stage, const RegisterRevisions& blocks,
                              std::uint64_t ceiling = UINT64_MAX);""")
    p.write_text(s)
    p=root/"src/shader.cpp"
    s=p.read_text()
    a=s.index("std::uint64_t uniformRevision(")
    b=s.index("std::uint64_t uniformFingerprint(",a)
    fn=s[a:b]
    for proof in ("blocks.floatBlocks[block] <= revision", "mask == 0xffffu",
                  "blocks.floats[start + __builtin_ctz(regs)]",
                  "blocks.ints[__builtin_ctz(bits)]",
                  "blocks.bools[__builtin_ctz(bits)]"):
        if proof not in fn:raise RuntimeError("V133 revision scan proof missing: "+proof)
    s=s[:a]+"""std::uint64_t uniformRevision(const ShaderStage& stage, const RegisterRevisions& blocks,
                              std::uint64_t ceiling) {
    return m2v133::usedRevision(stage,blocks,ceiling);
}

"""+s[b:]
    shutil.copyfile(HERE/"revision.hpp",p.parent/"v133_revision.hpp")
    p.write_text('#include "v133_revision.hpp"\n'+s)
    # The only renderer call already checks registers.blocks and nonzero
    # revision. Registers documents stamps from that same revision sequence.
    p=root/"src/renderer.cpp"
    s=p.read_text()
    a=s.index("UniformSlice Renderer::Impl::uniformSlice(")
    b=s.index("\n}\n",a)+2
    fn=s[a:b]
    for proof in ("if (registers.blocks && registers.revision)",
                  "uniformRevision(code, *registers.blocks);"):
        if proof not in fn:raise RuntimeError("V133 caller proof missing: "+proof)
    fn=edit(fn,"uniformRevision(code, *registers.blocks);",
            "uniformRevision(code, *registers.blocks, registers.revision);")
    p.write_text(s[:a]+fn+s[b:])
    p=root/"include/m2vk.hpp"
    s=p.read_text()
    if "Optional last-change stamps from that same revision sequence." not in s:
        raise RuntimeError("V133 revision API contract missing")
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in ("blocks.floatBlocks[block] = revision;", "blocks.floatBlocks.fill(next);",
                  "registerRevisions[registerIndex] = revision;"):
        if proof not in s:raise RuntimeError("V133 bridge publication proof missing: "+proof)
    p.write_text(edit(s,"Mafia2 Vulkan V132 RegisterBlocks","Mafia2 Vulkan V133 RevisionBounds",2))
    print("V133: exact partial-block and global register-revision early exit")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
