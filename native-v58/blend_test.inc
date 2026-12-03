void verifyV58Blend(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8,0), src(2,187), End};
    const auto run=[&](bool enabled,VkBlendFactor dstFactor) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.batchAdjacentIndexedDraws=false;
        options.earlyOpaqueDepth=false;
        options.earlyCutoutTests=false;
        options.strictEarlyReadDepth=true;
        options.earlyBlendedReadDepth=enabled;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        const auto depthProgram=renderer.createProgram(bytes(VertexShader),bytes(DepthShader),layout);
        require(renderer.beginFrame(),"V58 needs frame");
        m2vk::Pass pass;
        pass.clearDepth=0.5f;
        renderer.beginPass(pass);
        renderer.clear({{0,0},{16,16}},true,{1,0,0,1},false,1,false,0);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=true;
        draw.state.depthWrite=false;
        draw.state.depthCompare=VK_COMPARE_OP_LESS_OR_EQUAL;
        draw.state.stencilTest=false;
        draw.state.blend=true;
        draw.state.colorSrc=VK_BLEND_FACTOR_SRC_ALPHA;
        draw.state.colorDst=dstFactor;
        draw.state.alphaSrc=VK_BLEND_FACTOR_ONE;
        draw.state.alphaDst=VK_BLEND_FACTOR_ZERO;
        float constants[224][4]{};
        constants[187][2]=1;constants[187][3]=0.5f;
        draw.pixelRegisters.floats=bytes(constants);
        draw.pixelRegisters.revision=1;
        draw.firstIndex=6;
        renderer.draw(draw); // Behind depth, no visible blue.
        draw.firstIndex=0;
        constants[187][2]=0;constants[187][1]=1;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw); // Visible green blended over red.
        const auto selected=renderer.stats().earlyBlendedDepthDraws;
        require(selected==(enabled?2u:0u),"V58 blended early-depth selection");
        // Query coverage must stay unchanged, even on an eligible draw.
        const auto query=std::make_shared<m2vk::Coverage>();
        renderer.beginOcclusion(query);
        renderer.draw(draw);
        renderer.endOcclusion();
        require(renderer.stats().earlyBlendedDepthDraws==selected,"V58 query must not use new path");
        // Alpha rejection, depth replacement and depth writes must not
        // select the new variant. Use the same covered geometry.
        draw.state.alphaCompare=VK_COMPARE_OP_GREATER;
        draw.state.alphaReference=255;
        renderer.draw(draw);
        require(renderer.stats().earlyBlendedDepthDraws==selected,"V58 alpha test guard");
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        draw.program=depthProgram;
        draw.firstIndex=6;
        constants[189][0]=0.1f;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw);
        require(renderer.stats().earlyBlendedDepthDraws==selected,"V58 depth replacement guard");
        draw.program=program;
        draw.firstIndex=0;
        draw.state.depthWrite=true;
        renderer.draw(draw);
        require(renderer.stats().earlyBlendedDepthDraws==selected,"V58 depth write guard");
        renderer.endPass();
        renderer.finishFrame(true);
        // readPixels waits for the submitted frame and collects its query pool.
        const auto pixels=renderer.readPixels();
        require(!query->pending && query->samples==256,"V58 query coverage mismatch");
        require(pixels.size()==16*16*4,"V58 image size");
        return pixels;
    };
    for(auto dst:{VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA,VK_BLEND_FACTOR_ONE})
        require(run(false,dst)==run(true,dst),"V58 blended image mismatch");
    std::cout<<"V58: alpha/additive blending and depth/query/alpha guards preserve reference pixels.\n";
}
