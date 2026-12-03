void verifyV69ResidentMips(bool validation) {
    for(bool enabled:{false,true}) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.exactMipRows=enabled;
        options.exactMipRect=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V69 frame");
        std::array<std::uint8_t,64> a{},b{};
        const auto first=renderer.uploadTexture({{4,4}},{a.data(),a.size()});
        // Other uploaded textures do not need comparison snapshots:
        // use >64KiB payloads to advance IDs without touching the cache.
        std::vector<std::uint8_t> large(256*128*4);
        for(unsigned i=0;i<15;++i)
            renderer.uploadTexture({{256,128}},{large.data(),large.size()});
        const auto second=renderer.uploadTexture({{4,4}},{b.data(),b.size()});
        require(second-first==16,"V69 collision handles");
        const std::array<std::uint32_t,6> dirty{1,0,0,0,0,0};
        const auto before=renderer.stats().textureBytes;
        for(unsigned i=0;i<16;++i) {
            a[0]^=1;b[4]^=1;
            renderer.updateTexture(first,{a.data(),a.size()},dirty);
            renderer.updateTexture(second,{b.data(),b.size()},dirty);
        }
        require(renderer.stats().textureBytes-before==(enabled?32u*4u:32u*64u),
                "V69 alternating partial upload bytes");
        const auto unchanged=renderer.stats().textureBytes;
        renderer.updateTexture(first,{a.data(),a.size()},dirty);
        renderer.updateTexture(second,{b.data(),b.size()},dirty);
        require(renderer.stats().textureBytes-unchanged==(enabled?0u:128u),
                "V69 exact unchanged uploads");
        renderer.beginPass();renderer.endPass();
        renderer.finishFrame(true);renderer.readPixels();
    }
    std::cout<<"V69: colliding texture IDs retain both exact shadows; partial/unchanged Vulkan transfer counts passed.\n";
}
