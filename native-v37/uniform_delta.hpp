#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif

namespace m2vk::work {
// The packed register representation is compared bit-for-bit, including padding.
// No reads from the GPU-visible destination are required.
inline unsigned dirtyRegisters64(const std::uint8_t* a, const std::uint8_t* b) {
#if defined(__aarch64__)
    const auto c0 = vceqq_u8(vld1q_u8(a), vld1q_u8(b));
    const auto c1 = vceqq_u8(vld1q_u8(a + 16), vld1q_u8(b + 16));
    const auto c2 = vceqq_u8(vld1q_u8(a + 32), vld1q_u8(b + 32));
    const auto c3 = vceqq_u8(vld1q_u8(a + 48), vld1q_u8(b + 48));
    if (vminvq_u8(vandq_u8(vandq_u8(c0, c1), vandq_u8(c2, c3))) == 255)
        return 0;
    return unsigned(vminvq_u8(c0) != 255) |
           (unsigned(vminvq_u8(c1) != 255) << 1) |
           (unsigned(vminvq_u8(c2) != 255) << 2) |
           (unsigned(vminvq_u8(c3) != 255) << 3);
#else
    if (!std::memcmp(a, b, 64)) return 0;
    unsigned mask = 0;
    for (unsigned i = 0; i < 4; ++i)
        if (std::memcmp(a + 16 * i, b + 16 * i, 16)) mask |= 1u << i;
    return mask;
#endif
}

inline std::size_t uploadRegisterDeltaV37(std::uint8_t* gpu, std::uint8_t* shadow,
                                        const std::uint8_t* next, std::size_t bytes) {
    struct Range { std::size_t first, end; };
    // A moderately fragmented sparse update should not force a full GPU upload.
    std::array<Range, 32> ranges;
    std::size_t count = 0, dirty = 0;
    const auto fullCopy = [&] {
        std::memcpy(gpu, next, bytes);
        std::memcpy(shadow, next, bytes);
        return bytes;
    };
    if (!bytes || !std::memcmp(shadow, next, bytes)) return 0;
    for (std::size_t line = 0; line < bytes; line += 64) {
        // Exact 256-byte comparisons skip four unchanged register groups.
        // Keep short blocks and every dirty group on the original path.
        if (bytes >= 512 && !(line & 255u) && bytes - line >= 256 &&
            !std::memcmp(shadow + line, next + line, 256)) {
            line += 192;
            continue;
        }
        const auto length = std::min<std::size_t>(64, bytes - line);
        unsigned mask = 0;
        if (length == 64) {
            mask = dirtyRegisters64(shadow + line, next + line);
        } else {
            for (std::size_t j = 0; j < length; j += 16) {
                if (std::memcmp(shadow + line + j, next + line + j,
                                std::min<std::size_t>(16, length - j)))
                    mask |= 1u << (j / 16);
            }
        }
        while (mask) {
            const unsigned j = static_cast<unsigned>(__builtin_ctz(mask));
            mask &= mask - 1;
            const auto first = line + 16 * j;
            const auto end = std::min(first + 16, bytes);
            dirty += end - first;
            if (dirty > bytes / 2) return fullCopy();
            if (count && ranges[count - 1].end == first) {
                ranges[count - 1].end = end;
            } else {
                if (count == ranges.size()) return fullCopy();
                ranges[count++] = {first, end};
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
