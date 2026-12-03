void verifyV72PartialRecovery(bool validation) {
    for(bool enabled:{false,true}) {
        m2vk::Options options;
        options.extent={16,16};options.validation=validation;
        options.exactMipRows=true;options.exactMipRect=true;
        options.recoverPartialMipShadows=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V72 frame");
        constexpr std::size_t faceBytes=64;
        std::array<std::uint8_t,6*faceBytes> data{};
        m2vk::TextureInfo info{{4,4}};info.cube=true;
        const auto cube=renderer.uploadTexture(info,{data.data(),data.size()});
        const std::array<std::uint8_t,faceBytes> filler{};
        for(unsigned i=0;i<16;++i)renderer.uploadTexture({{4,4}},{filler.data(),filler.size()});
        const std::array<std::uint32_t,6> face5{0,0,0,0,0,1},face0{1,0,0,0,0,0};
        const auto update=[&](const std::array<std::uint32_t,6>& mask) {
            auto before=renderer.stats().textureBytes;
            renderer.updateTexture(cube,{data.data(),data.size()},mask);
            return renderer.stats().textureBytes-before;
        };
        data[5*faceBytes]=1;
        data[0]=42; // changed CPU bytes not yet submitted to GPU
        require(update(face5)==faceBytes,"V72 first partial miss");
        require(update(face5)==(enabled?0u:faceBytes),"V72 recovered face unchanged");
        // Must upload face zero even though the same source array was
        // supplied with the earlier face-five request.
        require(update(face0)==faceBytes,"V72 unknown face must be uploaded");
        require(update(face0)==(enabled?0u:faceBytes),"V72 second face recovered");
        data[0]=43;
        require(update(face0)==(enabled?4u:faceBytes),"V72 exact texel after recovery");
        require(renderer.stats().mipPartialRecoveries==(enabled?1u:0u),"V72 recovery counter");
        require(renderer.stats().mipUnknownUploads==(enabled?1u:0u),"V72 unknown counter");
        renderer.beginPass();renderer.endPass();
        renderer.finishFrame(true);renderer.readPixels();
    }
    std::cout<<"V72: partial recovery, unknown face guard and exact transfer counts passed.\n";
}
