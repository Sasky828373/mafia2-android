void verifyV64CubeShadow(bool validation) {
    for(bool enabled:{false,true}) {
        m2vk::Options options;
        options.extent={16,16};
        options.validation=validation;
        options.exactMipRows=enabled;
        options.exactMipRect=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V64 frame");
        constexpr std::size_t faceBytes=4*4*4;
        std::array<std::uint8_t,6*faceBytes> data{};
        for(unsigned face=0;face<6;++face)
            std::fill_n(data.data()+face*faceBytes,faceBytes,std::uint8_t(10+face));
        const auto initial=data;
        m2vk::TextureInfo info{{4,4}};
        info.cube=true;
        const auto cube=renderer.uploadTexture(info,{data.data(),data.size()});
        const std::array<std::uint32_t,6> all{1,1,1,1,1,1};
        const auto update=[&](const std::array<std::uint32_t,6>& mask) {
            const auto before=renderer.stats().textureBytes;
            renderer.updateTexture(cube,{data.data(),data.size()},mask);
            return renderer.stats().textureBytes-before;
        };
        // Full change on all faces: renderer merges the six Vulkan regions.
        for(auto& c:data)c=std::uint8_t(c+32);
        require(update(all)==data.size(),"V64 complete six-face transfer");
        // Revert a non-first face to its original bytes. An old shadow
        // for this face would falsely classify the required upload as equal.
        std::copy_n(initial.data()+5*faceBytes,faceBytes,data.data()+5*faceBytes);
        const std::array<std::uint32_t,6> last{0,0,0,0,0,1};
        require(update(last)==faceBytes,"V64 stale cube face would skip required upload");
        require(update(all)==(enabled?0u:data.size()),"V64 all cube shadows retained");
        // Handles are sequential and the shadow has sixteen slots. Evict
        // this cube with sixteen subsequent uploads, then repopulate it.
        const std::array<std::uint8_t,faceBytes> filler{};
        for(unsigned i=0;i<16;++i)
            renderer.uploadTexture({{4,4}},{filler.data(),filler.size()});
        for(auto& c:data)c=std::uint8_t(c+16);
        require(update(all)==data.size(),"V64 full cache-miss upload");
        require(update(all)==(enabled?0u:data.size()),"V64 full upload must restore exact shadow");
        // After another eviction a partial miss must not seed a full shadow.
        for(unsigned i=0;i<16;++i)
            renderer.uploadTexture({{4,4}},{filler.data(),filler.size()});
        data[5*faceBytes]^=1;
        require(update(last)==faceBytes,"V64 partial cache-miss upload");
        require(update(last)==faceBytes,"V64 partial miss cannot seed unknown faces");
        // Submit all actual Vulkan copies and wait for their completion.
        renderer.beginPass();
        renderer.endPass();
        renderer.finishFrame(true);
        renderer.readPixels();
    }
    std::cout<<"V64: cube shadow face reversion, exact transfer counts and complete/partial cache-miss behavior passed.\n";
}
