void verifyV59WriteDepth(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8,0), src(2,187), End};
    const auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.batchAdjacentIndexedDraws=false;
        options.earlyOpaqueDepth=false;
        options.earlyCutoutTests=false;
        options.strictEarlyReadDepth=true;
        options.earlyBlendedReadDepth=false;
        options.earlyOpaqueWriteDepth=enabled;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        const auto depthProgram=renderer.createProgram(bytes(VertexShader),bytes(DepthShader),layout);
        require(renderer.beginFrame(),"V59 frame");
        m2vk::Pass pass;
        pass.clearDepth=1.0f;
        renderer.beginPass(pass);
        renderer.clear({{0,0},{16,16}},true,{0,0,0,1},false,1,false,0);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=true;
        draw.state.depthWrite=true;
        draw.state.depthCompare=VK_COMPARE_OP_LESS_OR_EQUAL;
        draw.state.stencilTest=false;
        draw.state.blend=false;
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        float constants[224][4]{};
        constants[187][1]=constants[187][3]=1;
        draw.pixelRegisters.floats=bytes(constants);
        draw.pixelRegisters.revision=1;
        draw.firstIndex=0;
        renderer.draw(draw); // Near geometry writes its depth.
        draw.firstIndex=6;
        constants[187][1]=0;constants[187][0]=1;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw); // Far geometry must fail after the near write.
        const auto selected=renderer.stats().earlyOpaqueWriteDraws;
        require(selected==(enabled?2u:0u),"V59 selection");
        auto query=std::make_shared<m2vk::Coverage>();
        renderer.beginOcclusion(query);
        renderer.draw(draw);
        renderer.endOcclusion();
        require(renderer.stats().earlyOpaqueWriteDraws==selected,"V59 query guard");
        // Alpha rejected near geometry must not modify the existing depth.
        draw.firstIndex=0;
        draw.state.alphaCompare=VK_COMPARE_OP_GREATER;
        draw.state.alphaReference=255;
        renderer.draw(draw);
        require(renderer.stats().earlyOpaqueWriteDraws==selected,"V59 alpha guard");
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        draw.state.depthWrite=false;
        renderer.draw(draw);
        require(renderer.stats().earlyOpaqueWriteDraws==selected,"V59 read-only guard");
        // Restore green before testing a replacing depth shader in the right half.
        constants[187][0]=0;constants[187][1]=1;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw);
        draw.state.depthWrite=true;
        draw.program=depthProgram;
        draw.firstIndex=6;
        draw.scissor={{8,0},{8,16}};
        constants[187][1]=0;constants[187][2]=1;
        constants[189][0]=0.1f;
        ++draw.pixelRegisters.revision;
        renderer.draw(draw);
        require(renderer.stats().earlyOpaqueWriteDraws==selected,"V59 replacing depth guard");
        renderer.endPass();
        renderer.finishFrame(true);
        require(!query->pending&&query->samples==0,"V59 hidden geometry query");
        const auto image=renderer.readPixels();
        require(image.size()==16*16*4,"V59 readback size");
        for(std::size_t p=0;p<image.size();p+=4) {
            const bool right=p/4%16>=8;
            require(image[p]==0 && image[p+1]==(right?0:255) &&
                    image[p+2]==(right?255:0) && image[p+3]==255,"V59 depth or color mismatch");
        }
        return image;
    };
    require(run(false)==run(true),"V59 depth-writing optimized/reference mismatch");
    std::cout<<"V59: opaque early depth writes, query/alpha/depth-output guards and reference pixels passed.\n";
}
