void verifyV135CopyProof(bool validation) {
    auto run=[&](bool reference) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.graphicsReference=reference;
        options.exactContainedCopies=!reference;
        options.multiRegionCopyCache=true;
        options.extendedRegionCopyCache=true;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V135 frame");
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
        fill(src,{1,0,0,1});
        fill(dst,{0,0,0,1});
        renderer.blit(src,{},dst,{},VK_FILTER_NEAREST);
        const VkRect2D rect{{2,1},{4,2}};
        auto before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,rect,dst,rect,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped-before==(reference?0u:1u),
                "V135 covered partial copy");
        before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(dst,rect,src,rect,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped-before==(reference?0u:1u),
                "V135 reverse partial copy");
        // New content must invalidate the proof, not be skipped.
        fill(src,{0,1,0,1});
        before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,rect,dst,rect,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V135 stale revision");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto pixels=renderer.readPixels();
        require(pixels.size()==8*4*4,"V135 readback size");
        for(std::size_t p=0;p<pixels.size();p+=4){
            const auto x=(p/4)%8,y=(p/4)/8;
            const bool green=x>=2&&x<6&&y>=1&&y<3;
            require(pixels[p]==(green?0:255)&&pixels[p+1]==(green?255:0)&&
                    pixels[p+2]==0&&pixels[p+3]==255,"V135 pixel mismatch");
        }
        return pixels;
    };
    require(run(true)==run(false),"V135 exact region/reference mismatch");
    std::cout<<"V135: covered and reverse copies skipped; stale writes and identical pixels verified.\n";
}
