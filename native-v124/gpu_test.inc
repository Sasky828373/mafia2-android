void verifyV124MaskedStores(const m2vk::VertexLayout& layout, bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8, 0), src(2, 187), End};
    const auto run = [&](bool omit) {
        m2vk::Options options;
        options.extent = {16,16};
        options.validation = validation;
        options.omitUnusedColorLoads = omit;
        options.batchAdjacentIndexedDraws = false;
        m2vk::Renderer renderer(options);
        const auto program = renderer.createProgram(bytes(VertexShader),bytes(SolidPixel),layout);
        require(renderer.beginFrame(),"V124 needs a recording frame");
        m2vk::Pass pass;
        pass.clearColor={1,0,0,1};
        pass.withDepth=true;
        pass.clearDepth=1;
        renderer.beginPass(pass);
        renderer.endPass();
        pass.keepColor=true;
        pass.keepDepth=true;
        pass.skipColorStoreMask=omit?1u:0u;
        renderer.beginPass(pass);
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=true;
        draw.state.depthWrite=true;
        draw.state.depthCompare=VK_COMPARE_OP_ALWAYS;
        draw.state.stencilTest=false;
        draw.state.alphaCompare=VK_COMPARE_OP_ALWAYS;
        draw.state.colorMask=0;
        draw.state.blend=true;
        draw.state.colorSrc=VK_BLEND_FACTOR_ONE;
        draw.state.colorDst=VK_BLEND_FACTOR_ONE;
        float constants[224][4]{};
        constants[187][1]=constants[187][3]=1;
        draw.pixelRegisters.floats=bytes(constants);
        const auto before=renderer.stats().draws;
        renderer.draw(draw);
        require(renderer.stats().draws==before+1,"V124 test must record a real depth-writing draw");
        renderer.endPass();
        require(renderer.stats().colorStoresOmitted==(omit?1u:0u),"V124 color store count");
        renderer.finishFrame(true);
        const auto image=renderer.readPixels();
        for(std::size_t p=0;p<image.size();p+=4)
            require(image[p]==255 && image[p+1]==0 && image[p+2]==0 && image[p+3]==255,
                    "V124 masked blended draw modified preserved color");
        return image;
    };
    require(run(false)==run(true),"V124 reference/omission image mismatch");
    std::cout << "V124: masked blended depth-writing draw preserves all color bytes.\n";
}
