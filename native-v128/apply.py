#!/usr/bin/env python3
"""V128: skip genuinely output-free XRGB alpha-only draws."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V128 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    # Actual backend behavior, not an inference from guest format alone.
    for proof in ("attachment.colorWriteMask &= ~VK_COLOR_COMPONENT_A_BIT;",
                  "if (renderOpaqueColors & (1u << (enabled.independentBlend ? i : 0)))",
                  "vk.renderOpaqueColors = pass.backbuffer && pass.opaqueBackbuffer ? 1 : 0;",
                  "// Translated D3D9 shaders have no storage or atomic writes."):
        if proof not in s:raise RuntimeError("V128 missing exact backend proof: "+proof)
    a=s.index("void Renderer::draw(const Draw& info)")
    b=s.index("void Renderer::clear(",a)
    draw=s[a:b]
    draw=edit(draw,'''    if (!vk.queryActive && !depthWrite && !stencilWrite && !colorWrites) {''',
        '''    // A single opaque target cannot accept alpha writes; the Vulkan
    // pipeline already masks that channel. Do not execute an entire draw
    // for an ineffective alpha-only write. The original attachment guard
    // above remains conservative. Preserve all depth/stencil and queries.
    const bool ineffectiveAlphaOnly = !vk.options.graphicsReference &&
        vk.renderColorCount == 1 && (vk.renderOpaqueColors & 1u) &&
        !(state.colorMask & ~VK_COLOR_COMPONENT_A_BIT);
    if (!vk.queryActive && !depthWrite && !stencilWrite &&
        (!colorWrites || ineffectiveAlphaOnly)) {''')
    # No extra activateCoverage call once a query has a physical slot.
    draw=edit(draw,"    if (vk.queryActive) vk.activateCoverage();",
                   "    if (vk.deferredCoverage) vk.activateCoverage();")
    s=s[:a]+draw+s[b:]
    p.write_text(s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V127 LazyCoverage","Mafia2 Vulkan V128 OpaqueNoOutput",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV127LazyCoverage(const m2vk::VertexLayout& layout,bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV127LazyCoverage(const m2vk::VertexLayout& layout,bool validation) {")
    s=edit(s,"    verifyV127LazyCoverage(layout, options.validation);",
           "    verifyV127LazyCoverage(layout, options.validation);\n    verifyV128OpaqueNoOutput(layout, options.validation);")
    p.write_text(s)
    print("V128: alpha-only XRGB no-output draws eliminated; RGBA, depth, stencil and query work preserved")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
