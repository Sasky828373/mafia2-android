void verifyV145Alpha(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8,0), src(2,187), End};
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={16,16};options.validation=validation;
        options.batchAdjacentIndexedDraws=false;
        options.earlyOpaqueDepth=false;options.earlyCutoutTests=false;
        options.strictEarlyReadDepth=false;options.earlyReadAlphaV145=enabled;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        const auto depthProgram=renderer.createProgram(bytes(VertexShader),bytes(DepthShader),layout);
        require(renderer.beginFrame(),"V145 frame");
        m2vk::Pass pass;pass.clearDepth=0.5f;
        renderer.beginPass(pass);
        renderer.clear({{0,0},{16,16}},true,{1,0,0,1},false,1,false,0);
        m2vk::Draw draw;
        draw.program=program;draw.vertexCount=8;draw.indexCount=6;
        draw.indices=bytes(indices);draw.vertices[0]=bytes(scene);
        draw.state.depthTest=true;draw.state.depthWrite=false;
        draw.state.depthCompare=VK_COMPARE_OP_LESS_OR_EQUAL;
        draw.state.stencilTest=false;draw.state.blend=true;
        draw.state.colorSrc=VK_BLEND_FACTOR_SRC_ALPHA;
        draw.state.colorDst=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
        draw.state.alphaSrc=VK_BLEND_FACTOR_ONE;draw.state.alphaDst=VK_BLEND_FACTOR_ZERO;
        draw.state.alphaCompare=VK_COMPARE_OP_GREATER;draw.state.alphaReference=127;
        float constants[224][4]{};
        constants[187][1]=1;constants[187][3]=0.75f;
        draw.pixelRegisters.floats=bytes(constants);
        draw.pixelRegisters.revision=1;draw.firstIndex=6;
        renderer.draw(draw); // occluded, alpha passes
        draw.firstIndex=0;
        renderer.draw(draw); // visible, alpha passes
        constants[187][1]=0;constants[187][2]=1;constants[187][3]=0.25f;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw); // visible but alpha rejects
        auto selected=renderer.stats().earlyReadAlphaDrawsV145;
        require(selected==(enabled?3u:0u),"V145 early alpha selection");
        auto query=std::make_shared<m2vk::Coverage>();
        renderer.beginOcclusion(query);
        renderer.draw(draw);renderer.endOcclusion();
        require(renderer.stats().earlyReadAlphaDrawsV145==selected,"V145 query guard");
        draw.state.depthWrite=true;renderer.draw(draw);
        require(renderer.stats().earlyReadAlphaDrawsV145==selected,"V145 depth write guard");
        draw.state.depthWrite=false;draw.program=depthProgram;
        constants[189][0]=0.1f;++draw.pixelRegisters.revision;
        renderer.draw(draw);
        require(renderer.stats().earlyReadAlphaDrawsV145==selected,"V145 shader depth guard");
        renderer.endPass();renderer.finishFrame(true);
        auto pixels=renderer.readPixels();
        require(!query->pending && query->samples==0,"V145 alpha query changed");
        require(pixels.size()==16*16*4,"V145 pixels");
        return pixels;
    };
    require(run(false)==run(true),"V145 early alpha image mismatch");
}
