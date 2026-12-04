#pragma once
#include <cstdint>
namespace m2v135 {
template<class R> inline bool equalExtent(const R& a,const R& b) {
    return a.extent.width==b.extent.width && a.extent.height==b.extent.height;
}
template<class R> inline bool contains(const R& outer,const R& inner) {
    using I=std::int64_t;
    return inner.offset.x>=outer.offset.x && inner.offset.y>=outer.offset.y &&
        I(inner.offset.x)+inner.extent.width<=I(outer.offset.x)+outer.extent.width &&
        I(inner.offset.y)+inner.extent.height<=I(outer.offset.y)+outer.extent.height;
}
// Applies only to an exact texel copy between identical formats,
// never a scaled/filtering blit. A recorded region proves equality
// of every pair of texels related by the same integer translation.
template<class R>
inline bool covered(const R& oldFrom,const R& oldTo,const R& from,const R& to) {
    using I=std::int64_t;
    return oldFrom.extent.width && oldFrom.extent.height &&
        from.extent.width && from.extent.height &&
        equalExtent(oldFrom,oldTo) && equalExtent(from,to) &&
        contains(oldFrom,from) && contains(oldTo,to) &&
        I(oldFrom.offset.x)-oldTo.offset.x==I(from.offset.x)-to.offset.x &&
        I(oldFrom.offset.y)-oldTo.offset.y==I(from.offset.y)-to.offset.y;
}
}
