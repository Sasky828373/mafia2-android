#pragma once
#include <cstddef>
#include <cstdint>
namespace m2v86 {
constexpr std::size_t MaxGeometry=16u*1024*1024;
constexpr std::size_t GeometryBudget=96u*1024*1024;
inline constexpr bool geometryFits(std::size_t size,std::size_t used,std::size_t limit=MaxGeometry) {
    return size && size<=limit && used<=GeometryBudget && size<=GeometryBudget-used;
}
template<class Rect>
inline bool fullRect(const Rect* rect,std::uint32_t width,std::uint32_t height) {
    if(!width || !height)return false;
    return !rect || (rect->left==0 && rect->top==0 &&
        std::int64_t(rect->right)==std::int64_t(width) &&
        std::int64_t(rect->bottom)==std::int64_t(height));
}
}
