void verifyV57Blocks(const m2vk::VertexLayout& layout,bool validation) {
    const auto run=[&](bool enabled,bool bc3) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.exactMipRows=enabled;
        options.exactMipRect=enabled;
        options.exactBlockRect=enabled;
        m2vk::Renderer renderer(options);
        const auto program=renderer.createProgram(bytes(VertexShader),bytes(PixelShader),layout);
        m2vk::SamplerInfo samplerInfo;
        samplerInfo.minFilter=samplerInfo.magFilter=VK_FILTER_NEAREST;
        const auto sampler=renderer.createSampler(samplerInfo);
        require(renderer.beginFrame(),"V57 requires frame");
        const std::size_t blockBytes=bc3?16:8,colorOffset=bc3?8:0;
        std::vector<std::uint8_t> data(4*blockBytes);
        // Four encoded blocks covering a 7x5 mip, including partial edges.
        for(std::size_t block=0;block<4;++block) {
            auto* p=data.data()+block*blockBytes;
            if(bc3){p[0]=255;p[1]=255;}
            p[colorOffset]=0x00;p[colorOffset+1]=0xf8; // RGB565 red
        }
        m2vk::TextureInfo info{{7,5}};
        info.format=bc3?VK_FORMAT_BC3_UNORM_BLOCK:VK_FORMAT_BC1_RGBA_UNORM_BLOCK;
        const auto texture=renderer.uploadTexture(info,{data.data(),data.size()});
        std::array<std::uint32_t,6> dirty{1,0,0,0,0,0};
        auto before=renderer.stats().textureBytes;
        auto update=[&]() {renderer.updateTexture(texture,{data.data(),data.size()},dirty);};
        update();
        require(renderer.stats().textureBytes-before==(enabled?0u:data.size()),"V57 identical BC bytes");
        before=renderer.stats().textureBytes;
        // Last block begins at (4,4); extent must be (3,1), not (4,4).
        data[3*blockBytes+colorOffset]=0xe0;data[3*blockBytes+colorOffset+1]=0x07;
        update();
        require(renderer.stats().textureBytes-before==(enabled?blockBytes:data.size()),"V57 edge block bytes");
        before=renderer.stats().textureBytes;
        data[colorOffset]=0x1f;data[colorOffset+1]=0x00;
        update();
        require(renderer.stats().textureBytes-before==(enabled?blockBytes:data.size()),"V57 first block bytes");
        before=renderer.stats().textureBytes;
        update();
        require(renderer.stats().textureBytes-before==(enabled?0u:data.size()),"V57 retained exact shadow");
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
    require(run(false,false)==run(true,false),"V57 BC1 reference pixel mismatch");
    require(run(false,true)==run(true,true),"V57 BC3 reference pixel mismatch");
    std::cout<<"V57: BC1/BC3 block uploads, partial edges, exact bytes and sampled pixels passed.\n";
}
