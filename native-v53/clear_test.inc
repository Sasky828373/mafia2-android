void verifyV53Aspects(const m2vk::VertexLayout& layout,bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8, 0), src(2, 187), End};
    const auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.perAspectClears=enabled;
        options.exactRepeatedClears=true;
        options.batchAdjacentIndexedDraws=false;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        require(renderer.beginFrame(),"V53 requires open frame");
        renderer.beginPass();
        const VkRect2D rect{{0,0},{16,16}};
        const std::array<float,4> black{0,0,0,1};
        renderer.clear(rect,true,black,false,1,false,0);
        renderer.clear(rect,false,black,true,0.5f,false,0);
        renderer.clear(rect,true,black,false,1,false,0);
        renderer.clear(rect,false,black,true,0.5f,false,0);
        require(renderer.stats().repeatedClearsSkipped==(enabled?2u:0u),"V53 interleaved aspect clears");
        // Mixed clear: retain the changed depth aspect even if color
        // already matches. Verify visibility depends on the new depth.
        renderer.clear(rect,true,black,true,0.3f,false,0);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=true;
        draw.state.depthWrite=false;
        draw.state.depthCompare=VK_COMPARE_OP_LESS_OR_EQUAL;
        float constants[224][4]{};
        constants[187][1]=constants[187][3]=1;
        draw.pixelRegisters.floats=bytes(constants);
        draw.firstIndex=0;
        renderer.draw(draw);
        // No clear record may survive a real draw.
        renderer.clear(rect,true,black,false,1,false,0);
        require(renderer.stats().repeatedClearsSkipped==(enabled?2u:0u),"V53 stale clear state after draw");
        renderer.draw(draw);
        renderer.endPass();
        renderer.finishFrame(true);
        return renderer.readPixels();
    };
    require(run(false)==run(true),"V53 attachment clear pixel comparison failed");
    std::cout<<"V53: interleaved and mixed aspect clears retain identical pixels.\n";
}
