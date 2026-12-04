void verifyV128OpaqueNoOutput(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8,0), src(2,187), End};
    const auto run=[&](bool reference,bool opaque) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.graphicsReference=reference;
        options.batchAdjacentIndexedDraws=false;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        require(renderer.beginFrame(),"V128 requires a frame");
        m2vk::Pass pass;
        pass.opaqueBackbuffer=opaque;
        pass.clearColor={1,0,0,1};
        pass.clearDepth=1;
        renderer.beginPass(pass);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.vertices[0]=bytes(scene);
        draw.indices=bytes(indices);
        draw.state.depthTest=draw.state.depthWrite=false;
        draw.state.stencilTest=false;
        draw.state.blend=false;
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        draw.state.colorMask=VK_COLOR_COMPONENT_A_BIT;
        float constants[224][4]{};
        constants[187][1]=1;
        constants[187][3]=0.25f;
        draw.pixelRegisters.floats=bytes(constants);
        const auto before=renderer.stats().draws;
        for(unsigned i=0;i<8;++i)renderer.draw(draw);
        require(renderer.stats().draws-before==(!reference&&opaque?0u:8u),
                "V128 incorrect alpha-only draw elimination");
        // Even a masked opaque draw has real sample-counting work under a query.
        const auto query=std::make_shared<m2vk::Coverage>();
        const auto qBefore=renderer.stats().draws;
        renderer.beginOcclusion(query);
        renderer.draw(draw);
        renderer.endOcclusion();
        require(renderer.stats().draws==qBefore+1,"V128 lost query draw");
        // Depth writes are also observable, regardless of color masking.
        const auto dBefore=renderer.stats().draws;
        draw.state.depthTest=draw.state.depthWrite=true;
        draw.state.depthCompare=VK_COMPARE_OP_ALWAYS;
        renderer.draw(draw);
        require(renderer.stats().draws==dBefore+1,"V128 lost depth-writing draw");
        renderer.endPass();
        renderer.finishFrame(true);
        const auto image=renderer.readPixels();
        require(!query->pending&&query->samples>0,"V128 query result lost");
        return std::make_pair(image,query->samples);
    };
    require(run(true,true)==run(false,true),"V128 opaque pixel/query mismatch");
    require(run(true,false)==run(false,false),"V128 RGBA pixel/query mismatch");
    std::cout<<"V128: 8 ineffective opaque draws removed; RGBA, query and depth-writing draws retained.\n";
}
