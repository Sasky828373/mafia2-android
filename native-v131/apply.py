#!/usr/bin/env python3
"""V131: precompute exact immutable shader constant packing/comparison plans."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V131 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/shader.hpp"
    s=p.read_text()
    s=edit(s,"struct ShaderStage {","struct ShaderStage {\n    m2v131::Plan uniformPlan;")
    p.write_text('#include "v131_uniform_plan.hpp"\n'+s)
    shutil.copyfile(HERE/"uniform_plan.hpp",p.parent/"v131_uniform_plan.hpp")
    p=root/"src/shader.cpp"
    s=p.read_text()
    a=s.index("ShaderStage copyStage(")
    b=s.index("ShaderPair translateShaders(",a)
    block=s[a:b]
    block=edit(block,"    return result;",'''    // Build once, after all uniforms and literal overlays are known.
    // On allocation failure keep the existing pack/match path.
    try {
        result.uniformPlan=m2v131::build(result,MOJOSHADER_UNIFORM_BOOL);
    } catch (const std::bad_alloc&) {
        result.uniformPlan={};
    }
    return result;''')
    s=s[:a]+block+s[b:]
    a=s.index("bool uniformsMatch(")
    b=s.index("\nvoid packUniforms(",a)
    block=s[a:b]
    block=edit(block,'''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};''',
        '''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};
    if(stage.uniformPlan.bytes && stage.uniformPlan.bytes==stage.uniformBytes)
        return m2v131::execute<true>(stage.uniformPlan,banks,MOJOSHADER_UNIFORM_BOOL,nullptr,previous);''')
    s=s[:a]+block+s[b:]
    a=s.index("void packUniforms(")
    block=s[a:]
    block=edit(block,'''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};''',
        '''    const std::array<Bytes, 3> banks{registers.floats, registers.ints, registers.bools};
    if(stage.uniformPlan.bytes && stage.uniformPlan.bytes==stage.uniformBytes){
        m2v131::execute<false>(stage.uniformPlan,banks,MOJOSHADER_UNIFORM_BOOL,out,nullptr);
        return;
    }''')
    p.write_text('#include <new>\n'+s[:a]+block)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V130 QueryOwnership","Mafia2 Vulkan V131 UniformPlan",2))
    print("V131: immutable bounded shader packing plan, direct exact comparison, literal values written once")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
