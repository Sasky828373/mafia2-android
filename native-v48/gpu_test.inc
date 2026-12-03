void verifyV48Work(const m2vk::VertexLayout& layout, bool validation) {
    constexpr std::uint32_t SolidPixel[] = {0xffff0300, Move, dst(8, 0), src(2, 187), End};
    const auto run = [&](bool enabled) {
        m2vk::Options options;
        options.extent = {16, 16};
        options.validation = validation;
        options.batchAdjacentIndexedDraws = false;
        options.earlyOpaqueDepth = false;
        options.earlyCutoutTests = false;
        options.strictEarlyReadDepth = enabled;
        options.exactRepeatedClears = enabled;
        m2vk::Renderer renderer(options);
        const auto program = renderer.createProgram(bytes(VertexShader), bytes(SolidPixel), layout);
        const auto replacesDepth = renderer.createProgram(bytes(VertexShader), bytes(DepthShader), layout);
        require(renderer.beginFrame(), "V48 needs an open frame");
        m2vk::Pass pass;
        pass.clearDepth = 0.5f;
        renderer.beginPass(pass);
        const std::array<float,4> black{0,0,0,1};
        renderer.clear({{0,0},{16,16}}, true, black, false, 1, false, 0);
        renderer.clear({{1,1},{4,4}}, true, black, false, 1, false, 0);
        m2vk::Draw draw;
        draw.program = program;
        draw.vertexCount = 8;
        draw.indexCount = 6;
        draw.indices = bytes(indices);
        draw.vertices[0] = bytes(scene);
        draw.state.depthTest = true;
        draw.state.depthWrite = false;
        draw.state.depthCompare = VK_COMPARE_OP_LESS_OR_EQUAL;
        draw.state.stencilTest = false;
        draw.state.blend = false;
        draw.state.alphaCompare = VK_COMPARE_OP_ALWAYS;
        float constants[224][4]{};
        constants[187][0] = constants[187][3] = 1;
        draw.pixelRegisters.floats = bytes(constants);
        draw.firstIndex = 6;
        renderer.draw(draw); // Rejected by depth.
        draw.firstIndex = 0;
        constants[187][0] = 0;
        constants[187][1] = 1;
        renderer.draw(draw); // Visible.
        // Query coverage must stay exact and the early-read gate must exclude it.
        auto query = std::make_shared<m2vk::Coverage>();
        renderer.beginOcclusion(query);
        renderer.draw(draw);
        renderer.endOcclusion();
        // An intervening draw invalidates a prior clear.
        renderer.clear({{8,0},{8,16}}, true, black, false, 1, false, 0);
        require(renderer.stats().repeatedClearsSkipped == (enabled ? 1u : 0u),
                "V48 incorrectly skipped clear across a draw");
        // A depth-writing fragment shader must not receive forced early tests.
        draw.program = replacesDepth;
        draw.firstIndex = 6;
        draw.scissor = {{8,0},{8,16}};
        constants[187][1] = 0;
        constants[187][2] = constants[187][3] = 1;
        constants[189][0] = 0.1f;
        renderer.draw(draw);
        renderer.endPass();
        renderer.finishFrame(true);
        const auto image = renderer.readPixels();
        require(!query->pending && query->samples == 256, "V48 query coverage changed");
        require(renderer.stats().opaqueEarlyDepthDraws == (enabled ? 2u : 0u),
                "V48 strict early-read selection mismatch");
        for (std::size_t p=0; p<image.size(); p+=4) {
            const bool right=p/4%16>=8;
            require(image[p]==0 && image[p+1]==(right?0:255) &&
                    image[p+2]==(right?255:0) && image[p+3]==255,
                    "V48 visibility, depth or color mismatch");
        }
        return image;
    };
    require(run(false)==run(true), "V48 optimized/reference image mismatch");
    std::cout << "V48: exact repeated clears, early-read depth, shader depth output and query coverage passed.\n";
}
