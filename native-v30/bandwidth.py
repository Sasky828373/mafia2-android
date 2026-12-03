#!/usr/bin/env python3
"""V30: exact delta uploads and strictly masked depth-only rendering."""
from pathlib import Path
import sys

def edit(path, old, new, n=1):
    p = Path(path)
    s = p.read_text()
    if s.count(old) != n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

def renderer(root):
    root = Path(root)
    (root / "src/v30_bandwidth.hpp").write_text(r'''
#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace m2vk::work {
// The caller owns a completed (not in-flight) slot and its exact CPU
// shadow. Plan all runs first, then write only changed cache-line-sized
// spans. For dense changes prefer one bulk transfer.
inline std::size_t uploadUniformDelta(std::uint8_t* gpu, std::uint8_t* shadow,
                                      const std::uint8_t* next, std::size_t bytes) {
    constexpr std::size_t Block = 64, MaxBytes = 4096;
    if (bytes < 256 || bytes > MaxBytes) {
        std::memcpy(gpu, next, bytes);
        std::memcpy(shadow, next, bytes);
        return bytes;
    }
    if (!std::memcmp(shadow, next, bytes)) return 0;
    struct Range { std::size_t first, end; };
    std::array<Range, MaxBytes / Block> runs{};
    std::size_t count = 0, dirty = 0;
    for (std::size_t first = 0; first < bytes; first += Block) {
        const auto end = std::min(first + Block, bytes);
        if (!std::memcmp(shadow + first, next + first, end - first)) continue;
        dirty += end - first;
        if (count && runs[count - 1].end == first) runs[count - 1].end = end;
        else runs[count++] = {first, end};
        if (dirty > bytes / 2 || count > 8) {
            std::memcpy(gpu, next, bytes);
            std::memcpy(shadow, next, bytes);
            return bytes;
        }
    }
    for (std::size_t i = 0; i < count; ++i) {
        const auto first = runs[i].first, length = runs[i].end - first;
        std::memcpy(gpu + first, next + first, length);
        std::memcpy(shadow + first, next + first, length);
    }
    return dirty;
}

// All bound color attachments have zero effective write masks. Only
// non-discarding, non-depth-writing fragment shaders can be omitted;
// keep queries and stencil conservative, and keep real depth writes.
inline bool maskedDepthOnly(std::uint32_t writable, bool alphaAlways,
                            bool discards, bool writesDepth, bool depthWrite,
                            bool stencil, bool query) {
    return !writable && alphaAlways && !discards && !writesDepth &&
           depthWrite && !stencil && !query;
}
}
''')
    p = root / "src/renderer.cpp"
    edit(p, '#include "vk_functions.hpp"', '#include "vk_functions.hpp"\n#include "v30_bandwidth.hpp"')
    # Preserve the hash-bucket lookup and prefer a compatible completed
    # replacement, but never overwrite any slot used in this epoch.
    edit(p, '''            if (item.epoch != frame.uploadEpoch && (!replacement || item.epoch < replacement->epoch)) {''',
            '''            if (item.epoch != frame.uploadEpoch &&
                (!replacement || (item.layout == &layout && replacement->layout != &layout) ||
                 ((item.layout == &layout) == (replacement->layout == &layout) && item.epoch < replacement->epoch))) {''')
    edit(p, '''        auto* packed = shadow(replacementOffset);
        packUniforms(code, registers, packed);
        if (!frame.crossFrameUniformShadow.empty())
            std::memcpy(memory + replacementOffset, packed, code.uniformBytes);''',
            '''        auto* packed = shadow(replacementOffset);
        std::size_t uploadedBytes = code.uniformBytes;
        if (replacement->layout == &layout && !frame.crossFrameUniformShadow.empty() &&
            code.uniformBytes >= 256 && code.uniformBytes <= 4096) {
            std::array<std::uint8_t, 4096> next;
            packUniforms(code, registers, next.data());
            uploadedBytes = work::uploadUniformDelta(memory + replacementOffset, packed, next.data(), code.uniformBytes);
        } else {
            packUniforms(code, registers, packed);
            if (!frame.crossFrameUniformShadow.empty())
                std::memcpy(memory + replacementOffset, packed, code.uniformBytes);
        }''')
    # Existing V26 slot-generation update and full logical budget remain.
    edit(p, '''        counters.uniformBytes += code.uniformBytes;
        result.offset = replacementOffset;''',
            '''        counters.uniformBytes += uploadedBytes;
        counters.uniformBytesReused += code.uniformBytes - uploadedBytes;
        result.offset = replacementOffset;''')
    # A true depth-only draw can still have a bound color attachment
    # (D3D9 commonly leaves it attached with its write mask disabled).
    # No attachment omission, early tests, vertex variant or draw skipping.
    edit(p, '''    if (work::pureDepthFragmentOmission(colorAttachments, state.alphaCompare == VK_COMPARE_OP_ALWAYS,''',
            '''    if (!std::getenv("MAFIA2RE_VULKAN_NO_MASKED_DEPTH") &&
        work::maskedDepthOnly(writableColors(state, colorAttachments),
                             state.alphaCompare == VK_COMPARE_OP_ALWAYS,
                             pixel.discardsFragments, pixel.writesDepth,
                             state.depthTest && state.depthWrite, state.stencilTest, queryActive))
        return false;
    if (work::pureDepthFragmentOmission(colorAttachments, state.alphaCompare == VK_COMPARE_OP_ALWAYS,''')
    # Avoid per-draw environment lookups.
    edit(p, '''    if (!std::getenv("MAFIA2RE_VULKAN_NO_MASKED_DEPTH") &&''',
            '''    static const bool maskedDepthEnabled = std::getenv("MAFIA2RE_VULKAN_NO_MASKED_DEPTH") == nullptr;
    if (maskedDepthEnabled &&''')
    edit(root / "bridge.cpp", "Mafia2 Vulkan V29 WorkReduction", "Mafia2 Vulkan V30 Bandwidth", 2)
    (root / "tests/v30_bandwidth.cpp").write_text(r'''
#include "../src/v30_bandwidth.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
    using namespace m2vk::work;
    unsigned cases = 0;
    std::uint32_t seed = 0x7b53a19;
    auto random = [&] { seed = seed * 1664525u + 1013904223u; return seed; };
    for (unsigned trial=0; trial<8192; ++trial) {
        const auto size = 1u + random()%4096;
        std::vector<std::uint8_t> shadow(size+2, 0x65), gpu(shadow), next(shadow);
        for (std::size_t i=1; i<=size; ++i) shadow[i] = static_cast<std::uint8_t>(random()>>24);
        gpu = shadow; next = shadow;
        for (unsigned j=0; j<trial%256; ++j)
            next[1+random()%size] ^= static_cast<std::uint8_t>(1+random()%255);
        const auto written = uploadUniformDelta(gpu.data()+1, shadow.data()+1, next.data()+1, size);
        assert(written<=size && gpu==next && shadow==next);
        ++cases;
    }
    std::array<std::uint8_t,4096> gpu{}, shadow{}, next{};
    next[129]=1;
    assert(uploadUniformDelta(gpu.data(),shadow.data(),next.data(),next.size())==64);
    assert(gpu==next && shadow==next);
    assert(uploadUniformDelta(gpu.data(),shadow.data(),next.data(),next.size())==0);
    for (unsigned mask=0; mask<16; ++mask)
        for (unsigned bits=0; bits<64; ++bits) {
            const bool expected = !mask && (bits&1) && !(bits&2) && !(bits&4) &&
                                  (bits&8) && !(bits&16) && !(bits&32);
            assert(maskedDepthOnly(mask,bits&1,bits&2,bits&4,bits&8,bits&16,bits&32)==expected);
            ++cases;
        }
    std::printf("V30 exact upload and masked-depth decision tests: %u passed\n",cases);
}
''')
    print("V30: exact sparse uniform transfers, depth-only shader omission with all color masks disabled")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "renderer":
        renderer(sys.argv[2])
    else:
        raise SystemExit("usage: bandwidth.py renderer SOURCE_ROOT")
