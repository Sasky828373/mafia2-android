void verifyV140PassProof(bool validation) {
    auto run=[&](bool reference) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.graphicsReference=reference;
        options.multiRegionCopyCache=true;
        options.extendedRegionCopyCache=true;
        options.exactContainedCopies=!reference;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V140 frame");
        const auto a=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto b=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        auto fill=[&](m2vk::Texture image,std::array<float,4> color) {
            m2vk::Pass pass;
            pass.backbuffer=false;pass.withDepth=false;pass.outputCount=1;
            pass.outputs[0].target=image;
            pass.outputs[0].clearColor=color;
            pass.outputs[0].sampleAfter=false;
            renderer.beginPass(pass);renderer.endPass();
        };
        fill(a,{1,0,0,1});fill(b,{0,0,0,1});
        const VkRect2D left{{0,0},{4,4}},right{{4,0},{4,4}};
        renderer.blit(a,left,b,left,VK_FILTER_NEAREST);
        require(!renderer.repeatedFullCopy(a,b),"V140 incomplete union");
        renderer.blit(a,right,b,right,VK_FILTER_NEAREST);
        require(renderer.repeatedFullCopy(a,b)==!reference,"V140 complete union proof");
        fill(a,{0,1,0,1});
        require(!renderer.repeatedFullCopy(a,b),"V140 stale source");
        renderer.blit(a,{},b,{},VK_FILTER_NEAREST);
        require(renderer.repeatedFullCopy(b,a)==!reference,"V140 reverse proof");
        fill(b,{0,0,1,1});
        require(!renderer.repeatedFullCopy(b,a),"V140 reverse invalidation");
        renderer.blit(b,{},a,{},VK_FILTER_NEAREST);
        renderer.blit(a,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V140 readback");
        for(std::size_t p=0;p<pixels.size();p+=4)
            require(pixels[p]==0 && pixels[p+1]==0 && pixels[p+2]==255 && pixels[p+3]==255,"V140 pixel mismatch");
        return pixels;
    };
    require(run(true)==run(false),"V140 reference mismatch");
}
