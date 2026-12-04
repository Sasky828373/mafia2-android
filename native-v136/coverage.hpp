#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstddef>
namespace m2v136 {
using I=std::int64_t;
struct Box { I x0,y0,x1,y1; };
inline bool overlaps(const Box& a,const Box& b) {
    return a.x0<b.x1 && b.x0<a.x1 && a.y0<b.y1 && b.y0<a.y1;
}
template<class R> Box box(const R& r) {
    return {r.offset.x,r.offset.y,I(r.offset.x)+r.extent.width,I(r.offset.y)+r.extent.height};
}
// The copy history is bounded. Clip every matching exact translation to
// the request. Reject overlaps rather than double-counting texels.
template<class R,class Entry,std::size_t N,class Eligible>
bool covered(const R& from,const R& to,const std::array<Entry,N>& history,Eligible eligible) {
    if (!from.extent.width || !from.extent.height ||
        from.extent.width!=to.extent.width || from.extent.height!=to.extent.height) return false;
    const auto request=box(to);
    const I dx=I(from.offset.x)-to.offset.x,dy=I(from.offset.y)-to.offset.y;
    std::uint64_t left=std::uint64_t(to.extent.width)*to.extent.height;
    std::array<Box,N> clips{};
    std::size_t used=0;
    for (const auto& e:history) {
        if (!eligible(e) || e.from.extent.width!=e.to.extent.width ||
            e.from.extent.height!=e.to.extent.height ||
            I(e.from.offset.x)-e.to.offset.x!=dx || I(e.from.offset.y)-e.to.offset.y!=dy) continue;
        const auto b=box(e.to);
        const Box c{std::max(b.x0,request.x0),std::max(b.y0,request.y0),
                    std::min(b.x1,request.x1),std::min(b.y1,request.y1)};
        if (c.x0>=c.x1 || c.y0>=c.y1) continue;
        for(std::size_t i=0;i<used;++i) if(overlaps(c,clips[i])) return false;
        const auto area=std::uint64_t(c.x1-c.x0)*std::uint64_t(c.y1-c.y0);
        if(area>left) return false;
        left-=area;
        clips[used++]=c;
        if(!left) return true;
    }
    return false;
}
}
