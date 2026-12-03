#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2vk::work {
// Read ordinary cached CPU memory only. This is a work-selection hint,
// not an equality test. A false positive only costs a bounded exact scan.
inline bool likelySparseGeometry(const std::uint8_t* old, const std::uint8_t* next,
                                 std::size_t first, std::size_t end) {
    constexpr std::size_t line = 64;
    const auto length = end - first;
    if (length < 4096 || length > 1024 * 1024) return false;
    unsigned matches = 0;
    for (unsigned i = 0; i < 4; ++i) {
        const auto offset = first + ((length - line) * (2 * i + 1)) / 8;
        if (!std::memcmp(old + offset, next + offset, line) && ++matches == 2)
            return true;
    }
    return false;
}
inline bool maskedFragmentCanBeOmitted(bool enabled, unsigned writableAttachments,
                                       bool alphaAlways, bool affectsDepthOrCoverage) {
    return enabled && !writableAttachments && alphaAlways && !affectsDepthOrCoverage;
}
}
