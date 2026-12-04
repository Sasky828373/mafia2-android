#!/usr/bin/env python3
"""V125: canonicalize ineffective attachment write channels before pipeline lookup."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V125 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    start=s.index("PipelineBinding Renderer::Impl::pipeline(")
    end=s.index("\n}\n",start)+2
    fn=s[start:end]
    # The existing pipeline creator already masks A for opaque XRGB.
    # Canonicalize before blend normalization and key lookup so equivalent
    # state does not create multiple pipelines. No multi-target change.
    for proof in ("attachment.colorWriteMask &= ~VK_COLOR_COMPONENT_A_BIT;",
                  "if (renderOpaqueColors & (1u << (enabled.independentBlend ? i : 0)))",
                  "const PipelineKey key{", "if (!attachment.colorWriteMask)"):
        if proof not in fn:
            raise RuntimeError("V125 missing backend proof: "+proof)
    fn=edit(fn,'''    if (state.blend) {
        // MIN/MAX select a component without applying the factors.''','''    // No absent attachment can consume its color mask. XRGB already
    // discards alpha writes below; normalize the actual write mask before
    // constructing the blend state and pipeline key. Preserve RGB factors
    // that use source/destination alpha and all shader alpha/depth tests.
    if (!options.graphicsReference && renderColorCount <= 1) {
        state.otherColorMasks = {};
        if (!renderColorCount)
            state.colorMask = 0;
        else if (renderOpaqueColors & 1u)
            state.colorMask &= ~VK_COLOR_COMPONENT_A_BIT;
    }
    if (state.blend) {
        // MIN/MAX select a component without applying the factors.''')
    p.write_text(s[:start]+fn+s[end:])
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V124 MaskedStores","Mafia2 Vulkan V125 CanonicalBlend",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV124MaskedStores(const m2vk::VertexLayout& layout, bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV124MaskedStores(const m2vk::VertexLayout& layout, bool validation) {")
    s=edit(s,"    verifyV124MaskedStores(layout, options.validation);",
           "    verifyV124MaskedStores(layout, options.validation);\n    verifyV125CanonicalBlend(layout, options.validation);")
    p.write_text(s)
    print("V125: single/zero-color pipeline canonicalization; opaque alpha write channel removed before key normalization")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
