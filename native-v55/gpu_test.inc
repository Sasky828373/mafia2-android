void verifyV55MipRows(const m2vk::VertexLayout& layout,bool validation) {
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.exactMipRows=enabled;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(PixelShader),layout);
        m2vk::SamplerInfo samplerInfo;
        samplerInfo.minFilter=samplerInfo.magFilter=VK_FILTER_NEAREST;
        const auto sampler=renderer.createSampler(samplerInfo);
        require(renderer.beginFrame(),"V55 requires frame");
        std::array<std::uint8_t,8*8*4> data{};
        for(std::size_t i=0;i<data.size();i+=4) {data[i]=255;data[i+3]=255;}
        const auto texture=renderer.uploadTexture({{8,8}}, {data.data(),data.size()});
        const auto start=renderer.stats().textureBytes;
        std::array<std::uint32_t,6> dirty{1,0,0,0,0,0};
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-start==(enabled?0u:256u),"V55 unchanged mip bytes");
        auto before=renderer.stats().textureBytes;
        for(std::size_t i=3*8*4;i<4*8*4;i+=4){data[i]=0;data[i+1]=255;}
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-before==(enabled?32u:256u),"V55 changed row bytes");
        before=renderer.stats().textureBytes;
        for(std::size_t i=7*8*4;i<data.size();i+=4){data[i]=0;data[i+2]=255;}
        renderer.updateTexture(texture,{data.data(),data.size()},dirty);
        require(renderer.stats().textureBytes-before==(enabled?32u:256u),"V55 shadow update bytes");
        renderer.beginPass();
        m2vk::Draw draw;
        draw.program=program;
        draw.vertexCount=8;
        draw.indexCount=6;
        draw.indices=bytes(indices);
        draw.vertices[0]=bytes(scene);
        draw.state.depthTest=false;
        draw.state.depthWrite=false;
        draw.pixelTextures[0]={texture,sampler};
        float constants[224][4]{};
        constants[187][0]=constants[187][1]=constants[187][2]=constants[187][3]=1;
        draw.pixelRegisters.floats=bytes(constants);
        renderer.draw(draw);
        renderer.endPass();
        renderer.finishFrame(true);
        return renderer.readPixels();
    };
    require(run(false)==run(true),"V55 exact row update pixel mismatch");
    std::cout<<"V55: full/reference and row-band transfers match pixels and byte counts.\n";
}
