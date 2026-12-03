#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>

namespace m2v46 {
inline int sizeClass(const uint32_t* classes, int count, uint32_t total) {
    if (total <= 512) return int((total ? total - 1 : 0) >> 5);
    const auto* p = std::lower_bound(classes + 16, classes + count, total);
    return p == classes + count || *p == UINT32_MAX ? -1 : int(p - classes);
}
inline bool roundPages(uint32_t size, uint32_t page, uint32_t& rounded) {
    const uint64_t n = (uint64_t(size ? size : 1) + page - 1) & ~uint64_t(page - 1);
    if (n > UINT32_MAX) return false;
    rounded = uint32_t(n);
    return true;
}
constexpr uint32_t X = 0x466f45du, Y = 0x127409fu, Z = 0x4f9ffb7u;
constexpr uint32_t childOffsets[8] = {0, X, Y, X+Y, Z, Z+X, Z+Y, Z+X+Y};
inline uint32_t childBase(uint32_t x, uint32_t y, uint32_t z) {
    return 2u * (x*X + y*Y + z*Z);
}
inline unsigned takeChild(uint32_t& mask) {
    const unsigned b = unsigned(__builtin_ctz(mask));
    mask &= mask - 1;
    return b;
}
}
