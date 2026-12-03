#pragma once
#include "v67_scan.hpp"
namespace m2vk::work {
struct ScanRect { std::size_t x=0,y=0,width=0,height=0; };
inline ScanRect scanRect(const unsigned char* old,const unsigned char* next,
                         std::size_t cols,std::size_t rows,std::size_t bytes) {
    if(!cols||!rows||!bytes)return {};
    const auto pitch=cols*bytes;
    const auto top=firstChangedUnit(old,next,rows,pitch);
    if(top==rows)return {};
    const auto bottom=lastChangedUnit(old,next,top+1,rows,pitch);
    std::size_t left=cols,right=0;
    for(auto y=top;y<bottom&&(left||right<cols);++y) {
        const auto* a=old+y*pitch;
        const auto* b=next+y*pitch;
        left=firstChangedUnit(a,b,left,bytes);
        right=lastChangedUnit(a,b,right,cols,bytes);
    }
    return {left,top,right-left,bottom-top};
}
}
