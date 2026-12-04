void verifyV136Union(bool validation) {
    auto run=[&](bool reference) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.graphicsReference=reference;
        options.exactContainedCopies=!reference;
        options.multiRegionCopyCache=true;
        options.extendedRegionCopyCache=true;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V136 frame");
        const auto src=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto dst=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        auto fill=[&](m2vk::Texture image,std::array<float,4> color) {
            m2vk::Pass pass;
            pass.backbuffer=false;pass.withDepth=false;pass.outputCount=1;
            pass.outputs[0].target=image;
            pass.outputs[0].clearColor=color;
            pass.outputs[0].sampleAfter=false;
            renderer.beginPass(pass);renderer.endPass();
        };
        fill(src,{1,0,0,1});fill(dst,{0,0,0,1});
        const VkRect2D left{{0,0},{4,4}},right{{4,0},{4,4}};
        renderer.blit(src,left,dst,left,VK_FILTER_NEAREST);
        renderer.blit(src,right,dst,right,VK_FILTER_NEAREST);
        auto before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,{},dst,{},VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped-before==(reference?0u:1u),
                "V136 split full region");
        fill(src,{0,1,0,1});
        before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,{},dst,{},VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V136 stale source");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V136 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4)
            require(pixels[p]==0 && pixels[p+1]==255 && pixels[p+2]==0 && pixels[p+3]==255,
                    "V136 pixel mismatch");
        return pixels;
    };
    require(run(true)==run(false),"V136 reference mismatch");
}
