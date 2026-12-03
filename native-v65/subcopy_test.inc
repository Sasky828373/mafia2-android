void verifyV65Subcopy(bool validation) {
    auto run=[&](bool enabled) {
        m2vk::Options options;
        options.extent={8,4};
        options.validation=validation;
        options.exactContainedCopies=enabled;
        m2vk::Renderer renderer(options);
        require(renderer.beginFrame(),"V65 frame");
        const auto src=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        const auto dst=renderer.createRenderTarget({8,4},VK_FORMAT_R8G8B8A8_UNORM);
        m2vk::Pass pass;
        pass.backbuffer=false;
        pass.withDepth=false;
        pass.outputCount=1;
        pass.outputs[0].target=src;
        pass.outputs[0].clearColor={1,0,0,1};
        pass.outputs[0].sampleAfter=false;
        renderer.beginPass(pass);
        renderer.clear({{4,0},{4,4}},true,{0,1,0,1},false,1,false,0);
        renderer.endPass();
        renderer.blit(src,{},dst,{},VK_FILTER_NEAREST);
        const VkRect2D right{{4,0},{4,4}},left{{0,0},{4,4}};
        const auto start=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,right,dst,right,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped-start==(enabled?1u:0u),"V65 contained copy");
        const auto before=renderer.stats().repeatedImageCopiesSkipped;
        renderer.blit(src,left,dst,right,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V65 shifted copy must execute");
        // Verify the shifted copy actually changed the destination.
        std::array<std::uint8_t,8*4*4> pixels{};
        renderer.readColorTarget(dst,0,pixels.data(),pixels.size());
        for(std::size_t p=0;p<pixels.size();p+=4)
            require(pixels[p]==255&&pixels[p+1]==0&&pixels[p+2]==0&&pixels[p+3]==255,"V65 shifted copy pixel");
        // Old full-copy coverage was invalidated by the overlapping write.
        renderer.blit(src,right,dst,right,VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V65 overlapping history invalidation");
        // Source and destination extents differ: scaling is never contained.
        renderer.blit(src,left,dst,{{4,0},{2,4}},VK_FILTER_NEAREST);
        require(renderer.stats().repeatedImageCopiesSkipped==before,"V65 scaled copy must execute");
        renderer.blit(dst,{},0,{},VK_FILTER_NEAREST);
        renderer.finishFrame(true);
        const auto image=renderer.readPixels();
        require(image.size()==pixels.size(),"V65 final image size");
        for(std::size_t p=0;p<image.size();p+=4) {
            const bool green=(p/4)%8>=6;
            require(image[p]==(green?0:255)&&image[p+1]==(green?255:0)&&
                    image[p+2]==0&&image[p+3]==255,"V65 final pixel mismatch");
        }
        return image;
    };
    require(run(false)==run(true),"V65 contained-copy reference mismatch");
    std::cout<<"V65: exact contained copies, shifted/scaled guards, overlap invalidation and pixel comparisons passed.\n";
}
