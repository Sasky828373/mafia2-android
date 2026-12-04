#!/usr/bin/env python3
"""V149: whole identity-blend draws eliminated and colorless shadow shader trial."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V149 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"include/m2vk.hpp"
    s=p.read_text()
    s=edit(s,"    bool earlyReadAlphaV145 = false;",
        "    bool earlyReadAlphaV145 = false;\n    bool identityBlendV149 = false;\n    bool reduceColorlessV149 = false;")
    s=edit(s,"    std::uint64_t earlyReadAlphaDrawsV145 = 0;",
        "    std::uint64_t earlyReadAlphaDrawsV145 = 0;\n    std::uint64_t reducedColorlessModulesV149 = 0;")
    p.write_text(s)
    p=root/"src/renderer.cpp"
    s=p.read_text()
    a=s.index("void Renderer::draw(const Draw& info)")
    b=s.index("void Renderer::clear(",a)
    block=s[a:b]
    old='''    if (!vk.queryActive && !depthWrite && !stencilWrite &&
        (!colorWrites || (!(state.colorMask & ~VK_COLOR_COMPONENT_A_BIT) &&
            !vk.options.graphicsReference && vk.renderColorCount == 1 &&
            (vk.renderOpaqueColors & 1u)))) {'''
    new='''    // Exact destination-preserving blend on a single linear 8-bit UNORM
    // target. No floating/HDR, sRGB, MIN/MAX, MRT, queries or depth/stencil
    // writes. Color factors ZERO/ONE are not an approximation.
    if (!vk.queryActive && !depthWrite && !stencilWrite &&
        (!colorWrites || (!(state.colorMask & ~VK_COLOR_COMPONENT_A_BIT) &&
            !vk.options.graphicsReference && vk.renderColorCount == 1 &&
            (vk.renderOpaqueColors & 1u)) ||
         (vk.options.identityBlendV149 && !vk.options.graphicsReference &&
            vk.renderColorCount == 1 &&
            (vk.renderFormats[0] == VK_FORMAT_R8G8B8A8_UNORM ||
             vk.renderFormats[0] == VK_FORMAT_B8G8R8A8_UNORM) &&
            state.blend && state.colorOp == VK_BLEND_OP_ADD &&
            state.alphaOp == VK_BLEND_OP_ADD &&
            state.colorSrc == VK_BLEND_FACTOR_ZERO &&
            state.colorDst == VK_BLEND_FACTOR_ONE &&
            state.alphaSrc == VK_BLEND_FACTOR_ZERO &&
            state.alphaDst == VK_BLEND_FACTOR_ONE))) {'''
    block=edit(block,old,new)
    s=s[:a]+block+s[b:]
    s=edit(s,'''    const bool reduceFragment = options.omitUnusedFragmentShaders && shadeFragments &&
        requested.alphaCompare == VK_COMPARE_OP_ALWAYS && program.code.pixel.affectsDepthOrCoverage() &&
        !writableColors(requested, renderColorAttachments & program.code.pixel.colors);''',
        '''    const bool reduceFragment =
        (options.omitUnusedFragmentShaders ||
         (options.reduceColorlessV149 && !options.graphicsReference && !queryActive)) &&
        shadeFragments && requested.alphaCompare == VK_COMPARE_OP_ALWAYS &&
        program.code.pixel.affectsDepthOrCoverage() &&
        !writableColors(requested, renderColorAttachments & program.code.pixel.colors);''')
    a=s.index("VkShaderModule Renderer::Impl::fragmentModule(")
    b=s.index("bool Renderer::Impl::canReplaceWithoutBlending(",a)
    block=s[a:b]
    for proof in ("removeUserOutputs(program.code.pixel.spirv)", "if (coverage)", "if (status != VK_SUCCESS)"):
        if proof not in block:raise RuntimeError("V149 fragment proof missing: "+proof)
    block=edit(block,"    return entry->second;",
        "    if (coverage && options.reduceColorlessV149) ++counters.reducedColorlessModulesV149;\n    return entry->second;")
    s=s[:a]+block+s[b:]
    p.write_text(s)
    p=root/"bridge.cpp"
    s=p.read_text()
    s=edit(s,"            o.flushOcclusionQueries=v94Submit.queryFlush;",
        """            o.flushOcclusionQueries=v94Submit.queryFlush;
            o.identityBlendV149 = m2v144::candidate(true,
                gameMarker("mafia2-gfx-reference.enable"),
                gameMarker("mafia2-v144-baseline.enable"),
                gameMarker("mafia2-v149-no-identity.enable"));
            o.reduceColorlessV149 = !gameMarker("mafia2-gfx-reference.enable") &&
                !gameMarker("mafia2-v144-baseline.enable") &&
                gameMarker("mafia2-v149-colorless.enable");""")
    p.write_text(edit(s,"Mafia2 Vulkan V148 DrawReject","Mafia2 Vulkan V149 Colorless",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV128OpaqueNoOutput(const m2vk::VertexLayout& layout,bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV128OpaqueNoOutput(const m2vk::VertexLayout& layout,bool validation) {")
    s=edit(s,"    verifyV128OpaqueNoOutput(layout, options.validation);",
           "    verifyV128OpaqueNoOutput(layout, options.validation);\n    verifyV149Identity(layout, options.validation);\n    verifyV149Colorless(layout, options.validation);")
    p.write_text(s)
    print("V149: exact destination-identity UNORM blend elimination; independent colorless shader variant")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
