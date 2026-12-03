void verifyV54Regions(bool validation) {
    const auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.multiRegionCopyCache=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V54 requires a frame");
        const auto a=renderer.createRenderTarget({4,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto b=renderer.createRenderTarget({4,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto dst=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        auto fill=[&](m2vk::Texture image,std::array<float,4> color) {
            m2vk::Pass pass;
            pass.backbuffer=false;
            pass.withDepth=false;
            pass.outputCount=1;
            pass.outputs[0].target=image;
            pass.outputs[0].clearColor=color;
            pass.outputs[0].sampleAfter=false;
            renderer.beginPass(pass);renderer.endPass();
        };
        fill(a,{1,0,0,1});
        fill(b,{0,1,0,1});
        fill(dst,{0,0,0,1});
        const VkRect2D left{{0,0},{4,4}},right{{4,0},{4,4}};
        const auto copy=[&](m2vk::Texture src,VkRect2D rect) {
            renderer.blit(src,{},dst,rect,VK_FILTER_NEAREST);
        };
        const auto start=renderer.stats().repeatedImageCopiesSkipped;
        copy(a,left);copy(b,right);copy(a,left);
        require(renderer.stats().repeatedImageCopiesSkipped-start==(enabled?1u:0u),
                "V54 disjoint-copy record not reused");
        // Overwrite a single overlapping rectangle. An old left-side
        // record must never survive, while the disjoint right remains.
        renderer.blit(b,{{0,0},{1,1}},dst,{{0,0},{1,1}},VK_FILTER_NEAREST);
        const auto before=renderer.stats().repeatedImageCopiesSkipped;
        copy(a,left);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V54 stale overlapping copy");
        // Source revision changes invalidate exact records without hashes.
        fill(a,{0,0,1,1});
        copy(a,left);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V54 stale source revision");
        // Whole destination rendering invalidates both cached regions.
        fill(dst,{0,0,0,1});
        copy(a,left);copy(b,right);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V54 stale destination revision");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V54 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4) {
            const bool r=(p/4)%8>=4;
            require(pixels[p]==0 && pixels[p+1]==(r?255:0) &&
                    pixels[p+2]==(r?0:255) && pixels[p+3]==255,
                    "V54 region pixel mismatch");
        }
        return pixels;
    };
    require(run(false)==run(true),"V54 exact transfer reference mismatch");
    std::cout<<"V54: disjoint transfers, overlap/source/destination invalidation, identical pixels passed.\n";
}
