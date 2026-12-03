#include "query_progress.hpp"
#include "uniform_delta.hpp"
#include "v30_bandwidth.hpp"

#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <random>
#include <utility>
#include <vector>

using m2vk::work::QueryProgress;
using m2vk::work::uploadRegisterDelta;
using m2vk::work::uploadUniformDelta;

void checkQueries() {
    QueryProgress<2> progress;
    std::array<unsigned, 6> commits{};
    std::array<unsigned, 2> polls{};
    std::array<bool, 2> fence{};
    const auto collect = [&](auto first, auto end) {
        for (auto i = first; i < end; ++i)
            assert(++commits[i] == 1);
    };
    const auto ready = [&](auto part) { ++polls[part]; return fence[part]; };
    progress.pollEarly(0, ready, collect);
    assert(polls[0] == 0);

    progress.submitted = progress.earlyEnds[0] = 2;
    progress.pollEarly(1, ready, collect);
    assert(polls[0] == 1 && commits[1] == 0);
    fence[0] = true;
    progress.pollEarly(1, ready, collect);
    assert(polls[0] == 2 && commits[0] == 1 && commits[1] == 1 && commits[2] == 0);

    progress.submitted = progress.earlyEnds[1] = 4;
    progress.pollEarly(2, ready, collect);
    assert(polls[0] == 2 && polls[1] == 1 && commits[3] == 0);
    // The final fence also completes an early part that has never been collected.
    progress.submitted = 6;
    progress.complete(collect);
    assert(std::all_of(commits.begin(), commits.end(), [](auto n) { return n == 1; }));
    progress.pollEarly(0, ready, collect);
    assert(!progress.nextEarly && !progress.submitted && !progress.collected);

    commits = {};
    progress.submitted = progress.earlyEnds[1] = 1;
    fence[1] = true;
    progress.pollEarly(2, ready, collect);
    assert(polls[0] == 2 && polls[1] == 2 && commits[0] == 1);
    progress.complete(collect);
}

void checkUniformData() {
    std::mt19937 random(0x35636);
    std::array<std::uint8_t, 4098> shadow{}, gpu{}, next{};
    for (std::size_t iteration = 0; iteration < 4096; ++iteration) {
        const auto size = 256 + random() % 3841;
        const auto changes = iteration % 128;
        shadow.fill(0x55);
        gpu = next = shadow;
        for (std::size_t j = 0; j < changes; ++j)
            next[1 + random() % size] ^= 0xa5;
        const auto written = uploadRegisterDelta(gpu.data() + 1, shadow.data() + 1,
                                                  next.data() + 1, size);
        assert(written <= size && gpu == next && shadow == next);
        assert(uploadRegisterDelta(gpu.data() + 1, shadow.data() + 1,
                                   next.data() + 1, size) == 0);
    }
    shadow.fill(0);
    gpu = next = shadow;
    next[63] = 1;
    next[64] = 1;
    assert(uploadRegisterDelta(gpu.data(), shadow.data(), next.data(), 4096) == 32);
    assert(gpu == next && shadow == next);
}

using Slot = std::array<std::uint8_t, 4096>;
struct Measurement { std::size_t bytes = 0; double ms = 0; };

template <typename Upload>
Measurement measure(const std::vector<Slot>& updates, Upload upload) {
    Slot shadow{}, gpu{};
    Measurement result;
    const auto start = std::chrono::steady_clock::now();
    for (const auto& next : updates)
        result.bytes += upload(gpu.data(), shadow.data(), next.data(), next.size());
    result.ms = std::chrono::duration<double, std::milli>(
        std::chrono::steady_clock::now() - start).count();
    assert(gpu == updates.back() && shadow == updates.back());
    return result;
}

void benchmarkUniforms() {
    std::vector<Slot> updates(4096);
    for (std::size_t i = 1; i < updates.size(); ++i) {
        updates[i] = updates[i - 1];
        // Mutate two vec4 constants in different cache lines per update.
        const auto first = (i * 3 % 128) * 16;
        const auto second = (128 + i * 7 % 128) * 16;
        updates[i][first] ^= 0x5a;
        updates[i][second + 8] ^= 0xa5;
    }
    const auto before = measure(updates, uploadUniformDelta);
    const auto after = measure(updates, uploadRegisterDelta);
    assert(before.bytes == (updates.size() - 1) * 128);
    assert(after.bytes == (updates.size() - 1) * 32);
    std::printf("Sparse uniform test (4095 updates): V35 %zu bytes (%.3f ms), V36 %zu bytes (%.3f ms)\n",
                before.bytes, before.ms, after.bytes, after.ms);
}

int main() {
    checkQueries();
    checkUniformData();
    benchmarkUniforms();
    std::puts("V36 query progress, slot reuse and byte-exact uniform tests passed.");
}
