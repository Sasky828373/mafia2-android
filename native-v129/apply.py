#!/usr/bin/env python3
"""V129: move exact opaque alpha-only rejection ahead of texture prep."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V129 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in ("if (workReduction && !coverage && !clears && !pendingBackCopy.p)",
                  "p.opaqueBackbuffer = format(main.info.Format).components.a == VK_COMPONENT_SWIZZLE_ONE;",
                  "const bool ready = samePass ||",
                  "(!depth.p || !depthUsed() || surf(depth.p)->hasContents())",
                  "workReduction=false;"):
        if proof not in s:raise RuntimeError("V129 safety proof missing: "+proof)
    # Preserve the exact existing initialization/clear/query checks and
    # the original noColor case. Restrict additional bridge rejection to
    # one real opaque backbuffer; offscreen cases still use V128 backend.
    a=s.index("// Test cheap rejection candidates before touching attachment metadata.")
    b=s.index("resolvePassBindings();",a)
    block=s[a:b]
    block=edit(block,'''            const auto& target = surf(targets[0].p)->image->info;''',
        '''            const auto& target = surf(targets[0].p)->image->info;
            const bool opaqueAlphaOnly = d.state.colorMask == VK_COLOR_COMPONENT_A_BIT &&
                m2v129::opaqueAlphaNoOutput(colorAttachments == 1,
                    surf(targets[0].p)->image->back &&
                    format(target.Format).components.a == VK_COMPONENT_SWIZZLE_ONE,
                    d.state.colorMask, writtenDepthAspects() != 0);''')
    block=edit(block,"if (alphaNever || depthNever || noColor || outside) {",
                     "if (alphaNever || depthNever || noColor || opaqueAlphaOnly || outside) {")
    block=edit(block,"if (ready && (alphaNever || realDepth || noColor || exactRasterExtent)) {",
                     "if (ready && (alphaNever || realDepth || noColor || opaqueAlphaOnly || exactRasterExtent)) {")
    s=s[:a]+block+s[b:]
    shutil.copyfile(HERE/"policy.hpp",root/"src/v129_policy.hpp")
    p.write_text('#include "src/v129_policy.hpp"\n'+edit(s,"Mafia2 Vulkan V128 OpaqueNoOutput","Mafia2 Vulkan V129 EarlyNoOutput",2))
    p=root/"src/renderer.cpp"
    s=p.read_text()
    # Do not evaluate the additional opaque-target condition on ordinary
    # depth-writing or query draws. This is the same V128 predicate.
    s=edit(s,'''    const bool ineffectiveAlphaOnly = !vk.options.graphicsReference &&
        vk.renderColorCount == 1 && (vk.renderOpaqueColors & 1u) &&
        !(state.colorMask & ~VK_COLOR_COMPONENT_A_BIT);
    if (!vk.queryActive && !depthWrite && !stencilWrite &&
        (!colorWrites || ineffectiveAlphaOnly)) {''','''    if (!vk.queryActive && !depthWrite && !stencilWrite &&
        (!colorWrites || (!(state.colorMask & ~VK_COLOR_COMPONENT_A_BIT) &&
            !vk.options.graphicsReference && vk.renderColorCount == 1 &&
            (vk.renderOpaqueColors & 1u)))) {''')
    p.write_text(s)
    print("V129: existing guarded bridge early rejection before texture binding; short-circuit V128 backend check")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
