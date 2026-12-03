#pragma once
#include <cstddef>
#include <cstring>
namespace m2vk::work {
struct ChangedRect { std::size_t x=0,y=0,width=0,height=0; };
inline ChangedRect changedRect4(const unsigned char* old,const unsigned char* next,
                                std::size_t width,std::size_t height) {
    const auto pitch=width*4;
    std::size_t top=0,bottom=height;
    while(top<height && !std::memcmp(old+top*pitch,next+top*pitch,pitch))++top;
    if(top==height)return {};
    while(bottom>top+1 && !std::memcmp(old+(bottom-1)*pitch,next+(bottom-1)*pitch,pitch))--bottom;
    std::size_t left=width,right=0;
    for(auto y=top;y<bottom && (left || right<width);++y) {
        const auto* a=old+y*pitch;
        const auto* b=next+y*pitch;
        for(std::size_t x=0;x<left;++x)
            if(std::memcmp(a+x*4,b+x*4,4)){left=x;break;}
        for(std::size_t x=width;x>right;--x)
            if(std::memcmp(a+(x-1)*4,b+(x-1)*4,4)){right=x;break;}
    }
    return {left,top,right-left,bottom-top};
}
inline void copyRows(unsigned char* dst,std::size_t dstPitch,const unsigned char* src,
                     std::size_t srcPitch,std::size_t rowBytes,std::size_t rows) {
    if(!rowBytes || !rows)return;
    if(dstPitch==rowBytes && srcPitch==rowBytes) {
        std::memcpy(dst,src,rowBytes*rows);return;
    }
    for(std::size_t y=0;y<rows;++y)
        std::memcpy(dst+y*dstPitch,src+y*srcPitch,rowBytes);
}
}
