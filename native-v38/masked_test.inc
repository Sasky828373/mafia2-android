void verifyMaskedFragmentOmission(const m2vk::VertexLayout& layout, bool validation) {
    const auto run = [&](bool enabled) {
        m2vk::Options options;
        options.extent = {16, 16};
        options.validation = validation;
        options.omitUnusedFragmentShaders = false;
        options.maskedFragmentOmission = enabled;
        m2vk::Renderer renderer(options);
        const auto program = renderer.createProgram(bytes(VertexShader), bytes(PixelShader), layout);
        m2vk::SamplerInfo samplerInfo;
        samplerInfo.minFilter = samplerInfo.magFilter = VK_FILTER_NEAREST;
        const auto sampler = renderer.createSampler(samplerInfo);
        require(renderer.beginFrame(), "Masked-fragment test needs a frame");
        const auto image = renderer.uploadTexture({{2, 2}}, bytes(texels));
        m2vk::Draw draw;
        draw.program = program;
        draw.vertices[0] = bytes(scene);
        draw.indices = bytes(indices);
        draw.vertexCount = 8;
        draw.indexCount = 6;
        draw.pixelTextures[0] = {image, sampler};
        float constants[224][4]{};
        constants[187][0] = constants[187][2] = constants[187][3] = 1;
        constants[187][1] = 0.5f;
        draw.pixelRegisters.floats = bytes(constants);
        draw.pixelRegisters.revision = 1;
        draw.state.depthTest = false;
        draw.state.depthWrite = false;
        m2vk::Pass pass;
        pass.withDepth = false;
        renderer.beginPass(pass);
        renderer.draw(draw);
        draw.state.colorMask = 0;
        require(renderer.needsFragmentShader(program, draw.state, 1) == !enabled,
                "Masked shader decision differs from the requested reference");
        draw.state.alphaCompare = VK_COMPARE_OP_GREATER;
        require(renderer.needsFragmentShader(program, draw.state, 1),
                "Masked alpha-test shader must be retained");
        draw.state.alphaCompare = VK_COMPARE_OP_ALWAYS;
        auto query = std::make_shared<m2vk::Coverage>();
        renderer.beginOcclusion(query);
        renderer.draw(draw);
        renderer.endOcclusion();
        renderer.endPass();
        renderer.finishFrame(true);
        auto pixels = renderer.readPixels();
        verifyImage(pixels, options.extent);
        require(!query->pending && query->samples == 256,
                "Masked shader changed exact occlusion coverage");
        return pixels;
    };
    require(run(false) == run(true), "Masked fragment path changed color pixels");
    std::cout << "Masked fragment omission preserved pixels and exact occlusion coverage.\n";
}
