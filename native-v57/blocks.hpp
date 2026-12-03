#pragma once
#include <cstddef>
#include <cstring>
#include <algorithm>
namespace m2vk::work {
struct BlockRect { std::size_t x=0,y=0,width=0,height=0; };
inline BlockRect changedBlocks(const unsigned char* old,const unsigned char* next,
                               std::size_t cols,std::size_t rows,std::size_t bytes) {
    const auto pitch=cols*bytes;
    std::size_t top=0,bottom=rows;
    while(top<rows&&!std::memcmp(old+top*pitch,next+top*pitch,pitch))++top;
    if(top==rows)return {};
    while(bottom>top+1&&!std::memcmp(old+(bottom-1)*pitch,next+(bottom-1)*pitch,pitch))--bottom;
    std::size_t left=cols,right=0;
    for(auto y=top;y<bottom&&(left||right<cols);++y) {
        const auto* a=old+y*pitch;
        const auto* b=next+y*pitch;
        for(std::size_t x=0;x<left;++x)
            if(std::memcmp(a+x*bytes,b+x*bytes,bytes)){left=x;break;}
        for(std::size_t x=cols;x>right;--x)
            if(std::memcmp(a+(x-1)*bytes,b+(x-1)*bytes,bytes)){right=x;break;}
    }
    return {left,top,right-left,bottom-top};
}
inline BlockRect texelRect(BlockRect r,std::size_t width,std::size_t height,std::size_t block) {
    if(!r.width||!r.height)return {};
    const auto x=r.x*block,y=r.y*block;
    return {x,y,std::min(r.width*block,width-x),std::min(r.height*block,height-y)};
}
}
