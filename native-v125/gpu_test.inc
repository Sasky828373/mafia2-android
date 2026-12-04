void verifyV125CanonicalBlend(const m2vk::VertexLayout& layout, bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8, 0), src(2, 187), End};
    const auto run = [&](bool reference,bool opaque) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.graphicsReference=reference;
        options.batchAdjacentIndexedDraws=false;
        options.earlyOpaqueDepth=false;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        require(renderer.beginFrame(),"V125 needs a frame");
        m2vk::Pass pass;
        pass.opaqueBackbuffer=opaque;
        pass.withDepth=false;
        pass.clearColor={1,0,0,1};
        renderer.beginPass(pass);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=draw.state.depthWrite=false;
        draw.state.stencilTest=false;
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        draw.state.blend=true;
        draw.state.colorSrc=VK_BLEND_FACTOR_SRC_ALPHA;
        draw.state.colorDst=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
        float constants[224][4]{};
        constants[187][1]=1;
        constants[187][3]=0.5f;
        draw.pixelRegisters.floats=bytes(constants);
        const auto before=renderer.stats().pipelines;
        for(unsigned i=0;i<8;++i) {
            draw.state.colorMask=(i&1)?0xfu:7u;
            draw.state.alphaSrc=(i&1)?VK_BLEND_FACTOR_ZERO:VK_BLEND_FACTOR_ONE;
            draw.state.alphaDst=(i&1)?VK_BLEND_FACTOR_ONE:VK_BLEND_FACTOR_ZERO;
            // Keep the pipeline key path active rather than using a
            // caller-provided pipeline revision shortcut.
            draw.pipelineRevision=0;
            renderer.draw(draw);
        }
        const auto count=renderer.stats().pipelines-before;
        require(count==(!reference&&opaque?1u:2u),"V125 wrong distinct pipeline count");
        renderer.endPass();
        renderer.finishFrame(true);
        const auto image=renderer.readPixels();
        if(opaque)for(std::size_t p=3;p<image.size();p+=4)
            require(image[p]==255,"V125 opaque alpha changed");
        return image;
    };
    require(run(true,true)==run(false,true),"V125 opaque blend image mismatch");
    require(run(true,false)==run(false,false),"V125 alpha target image mismatch");
    std::cout << "V125: opaque blend pipelines 2 -> 1, RGBA variants distinct, reference pixels identical.\n";
}
