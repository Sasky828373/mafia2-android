#pragma once
#include <cstddef>
#include <cstring>
#include "v67_scan.hpp"
#include "v68_rect.hpp"
#include <algorithm>
namespace m2vk::work {
struct BlockRect { std::size_t x=0,y=0,width=0,height=0; };
inline BlockRect changedBlocks(const unsigned char* old,const unsigned char* next,
                               std::size_t cols,std::size_t rows,std::size_t bytes) {
    const auto r=scanRect(old,next,cols,rows,bytes);
    return {r.x,r.y,r.width,r.height};
}
inline BlockRect texelRect(BlockRect r,std::size_t width,std::size_t height,std::size_t block) {
    if(!r.width||!r.height)return {};
    const auto x=r.x*block,y=r.y*block;
    return {x,y,std::min(r.width*block,width-x),std::min(r.height*block,height-y)};
}
}
