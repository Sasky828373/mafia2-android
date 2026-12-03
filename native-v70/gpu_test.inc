void verifyV70ActiveMips(bool validation) {
    for(bool protect:{false,true}) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.exactMipRows=true;
        options.exactMipRect=true;
        options.protectActiveMipShadows=protect;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V70 frame");
        std::array<std::uint8_t,64> a{},b{},filler{};
        const auto first=renderer.uploadTexture({{4,4}},{a.data(),a.size()});
        for(unsigned i=0;i<7;++i)renderer.uploadTexture({{4,4}},{filler.data(),filler.size()});
        const auto second=renderer.uploadTexture({{4,4}},{b.data(),b.size()});
        require(second-first==8,"V70 same bucket");
        const std::array<std::uint32_t,6> dirty{1,0,0,0,0,0};
        renderer.updateTexture(first,{a.data(),a.size()},dirty);
        renderer.updateTexture(second,{b.data(),b.size()},dirty);
        require(renderer.stats().mipShadowHits==2,"V70 warm hits");
        // New cold uploads for both ways of each bucket.
        for(unsigned i=0;i<16;++i)renderer.uploadTexture({{4,4}},{filler.data(),filler.size()});
        require(renderer.stats().mipInitialSnapshotsSkipped==(protect?2u:0u),"V70 declined snapshots");
        require(renderer.stats().mipInitialBytesSkipped==(protect?128u:0u),"V70 snapshot bytes");
        const auto before=renderer.stats().textureBytes;
        a[0]=1;b[4]=1;
        renderer.updateTexture(first,{a.data(),a.size()},dirty);
        renderer.updateTexture(second,{b.data(),b.size()},dirty);
        require(renderer.stats().textureBytes-before==(protect?8u:128u),"V70 streaming transfer bytes");
        require(renderer.stats().mipShadowHits==(protect?4u:2u),"V70 final hits");
        require(renderer.stats().mipShadowMisses==(protect?0u:2u),"V70 final misses");
        renderer.beginPass();renderer.endPass();
        renderer.finishFrame(true);renderer.readPixels();
    }
    std::cout<<"V70: active shadow admission, streaming transfers and exact counters passed.\n";
}
