void verifyV127LazyCoverage(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8,0), src(2,187), End};
    const auto run=[&](bool reference) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.graphicsReference=reference;
        options.batchAdjacentIndexedDraws=false;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        require(renderer.beginFrame(),"V127 needs a frame");
        m2vk::Pass pass;
        pass.withDepth=false;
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
        float constants[224][4]{};
        constants[187][1]=constants[187][3]=1;
        draw.pixelRegisters.floats=bytes(constants);
        const auto empty=std::make_shared<m2vk::Coverage>();
        const auto visible=std::make_shared<m2vk::Coverage>();
        draw.state.alphaCompare=VK_COMPARE_OP_NEVER;
        const auto before=renderer.stats().draws;
        renderer.beginOcclusion(empty);
        renderer.draw(draw);
        renderer.endOcclusion();
        require(renderer.stats().draws==before,"V127 rejected draw should record no GPU draw");
        require(empty->pending==(reference?1u:0u),"V127 empty query pending count");
        require(empty->unsubmitted==empty->pending,"V127 empty query submit count");
        renderer.beginOcclusion(visible);
        renderer.draw(draw);
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        renderer.draw(draw);
        renderer.endOcclusion();
        require(visible->pending==1&&visible->unsubmitted==1,"V127 real query must allocate");
        // A later empty segment on a result with an earlier real segment
        // must not lose the earlier pending work or accumulated samples.
        draw.state.alphaCompare=VK_COMPARE_OP_NEVER;
        renderer.beginOcclusion(visible);
        renderer.draw(draw);
        renderer.endOcclusion();
        require(visible->pending==(reference?2u:1u),"V127 multi-segment pending count");
        renderer.endPass();
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(empty->pending==0&&empty->unsubmitted==0&&empty->samples==0,"V127 empty result");
        require(visible->pending==0&&visible->unsubmitted==0&&visible->samples>0,"V127 real result");
        return std::make_pair(pixels,visible->samples);
    };
    require(run(true)==run(false),"V127 lazy query pixel/sample mismatch");
    std::cout<<"V127: empty query segments avoid slots; nonempty multi-segment visibility and pixels identical.\n";
}
