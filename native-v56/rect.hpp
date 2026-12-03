#pragma once
#include <cstddef>
#include <cstring>
#include "v67_scan.hpp"
#include "v68_rect.hpp"
namespace m2vk::work {
struct ChangedRect { std::size_t x=0,y=0,width=0,height=0; };
inline ChangedRect changedRect4(const unsigned char* old,const unsigned char* next,
                                std::size_t width,std::size_t height) {
    const auto r=scanRect(old,next,width,height,4);
    return {r.x,r.y,r.width,r.height};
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
