#!/usr/bin/env python3
"""V119: remove ineffective dynamic depth and stencil commands."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V119 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    start=s.index("void Renderer::Impl::bindRasterDepth(")
    end=s.index("\n}\n",start)+2
    fn=s[start:end]
    fn=edit(fn,'''    next.depthCompare = next.depthTest ? requested.depthCompare : VK_COMPARE_OP_ALWAYS;''','''    next.depthCompare = m2v119::depthCompare(next.depthTest,frame.haveRasterDepth,
        options.graphicsReference,requested.depthCompare,VK_COMPARE_OP_ALWAYS,frame.rasterDepth.depthCompare);''')
    fn=edit(fn,'''            if (front == back)
                emit(VK_STENCIL_FACE_FRONT_AND_BACK, front);
            else {
                emit(VK_STENCIL_FACE_FRONT_BIT, front);
                emit(VK_STENCIL_FACE_BACK_BIT, back);
            }''','''            m2v119::stencil(frame.haveStencilOps,options.graphicsReference,
                frame.stencilOps[0],frame.stencilOps[1],front,back,
                [&](unsigned faces,const Key<4>& values) {
                    emit(static_cast<VkStencilFaceFlags>(faces),values);
                });''')
    # Preserve all existing invalidation points, pass order, depth test,
    # depth write, attachment policy and query behavior.
    if "frame.rasterDepth = next;" not in fn or "frame.haveStencilOps = true;" not in fn:
        raise RuntimeError("V119 state cache contract changed")
    shutil.copyfile(HERE/"state.hpp",p.parent/"v119_state.hpp")
    p.write_text('#include "v119_state.hpp"\n'+s[:start]+fn+s[end:])
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V118 QuietQuery","Mafia2 Vulkan V119 StateWork",2))
    print("V119: suppress inactive depth compare transitions and redundant stencil face commands; reference preserved")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
