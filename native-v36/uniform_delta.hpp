#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace m2vk::work {

// A packed D3D9 register is 16 bytes, including normalized bool padding.
// Probe a cache line at a time and split only dirty lines into registers.
inline std::size_t uploadRegisterDelta(std::uint8_t* gpu, std::uint8_t* shadow,
                                       const std::uint8_t* next, std::size_t bytes) {
    constexpr std::size_t LineBytes = 64;
    constexpr std::size_t RegisterBytes = 16;
    struct Range { std::size_t first, end; };
    std::array<Range, 12> ranges;
    std::size_t count = 0;
    std::size_t dirty = 0;
    const auto fullCopy = [&] {
        std::memcpy(gpu, next, bytes);
        std::memcpy(shadow, next, bytes);
        return bytes;
    };
    if (!std::memcmp(shadow, next, bytes))
        return 0;
    for (std::size_t line = 0; line < bytes; line += LineBytes) {
        const auto end = std::min(line + LineBytes, bytes);
        if (!std::memcmp(shadow + line, next + line, end - line))
            continue;
        for (auto first = line; first < end; first += RegisterBytes) {
            const auto last = std::min(first + RegisterBytes, end);
            if (!std::memcmp(shadow + first, next + first, last - first))
                continue;
            dirty += last - first;
            if (dirty > bytes / 2)
                return fullCopy();
            if (count && ranges[count - 1].end == first) {
                ranges[count - 1].end = last;
            } else {
                if (count == ranges.size())
                    return fullCopy();
                ranges[count++] = {first, last};
            }
        }
    }
    for (std::size_t i = 0; i < count; ++i) {
        const auto [first, end] = ranges[i];
        std::memcpy(gpu + first, next + first, end - first);
        std::memcpy(shadow + first, next + first, end - first);
    }
    return dirty;
}

}
