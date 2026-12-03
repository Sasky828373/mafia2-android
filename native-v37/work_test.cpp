#include "uniform_delta.hpp"
#include "query_cache.hpp"
#include "../native-v36/uniform_delta.hpp"
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <unordered_map>

int main() {
    using namespace m2vk::work;
    std::mt19937 rng(37);
    std::array<std::uint8_t, 4098> old{}, a{}, b{}, ga{}, gb{}, next{};
    for (unsigned i = 0; i < 8192; ++i) {
        const auto bytes = 1u + rng() % 4096u;
        old.fill(static_cast<std::uint8_t>(rng()));
        a = b = ga = gb = next = old;
        for (unsigned j = 0; j < i % 257; ++j) next[1 + rng() % bytes] ^= 0x5a;
        auto w36 = uploadRegisterDelta(ga.data()+1, a.data()+1, next.data()+1, bytes);
        auto w37 = uploadRegisterDeltaV37(gb.data()+1, b.data()+1, next.data()+1, bytes);
        assert(a == next && b == next && ga == next && gb == next);
        assert(w37 <= w36);
        assert(!uploadRegisterDeltaV37(gb.data()+1, b.data()+1, next.data()+1, bytes));
    }
    old.fill(0); a = b = ga = gb = next = old;
    for (unsigned i = 0; i < 13; ++i) next[64*i] = 1;
    auto w36 = uploadRegisterDelta(ga.data(), a.data(), next.data(), 4096);
    auto w37 = uploadRegisterDeltaV37(gb.data(), b.data(), next.data(), 4096);
    assert(w36 == 4096 && w37 == 208 && gb == next && b == next);
    std::printf("Sparse fragmented uniform: %zu -> %zu bytes\n", w36, w37);
    std::unordered_map<std::uint32_t, unsigned> states;
    QueryStateHot<unsigned> hot1, hot2;
    std::uint64_t epoch = 0;
    hot1.get(states, epoch, 42) = 17;
    assert(hot2.get(states, epoch, 42) == 17);
    for (unsigned i = 100; i < 10000; ++i) states[i] = i;
    assert(hot1.get(states, epoch, 42) == 17);
    assert(states.erase(42) == 1); ++epoch;
    assert(hot1.get(states, epoch, 42) == 0);
    hot1.get(states, epoch, 42) = 9;
    assert(hot2.get(states, epoch, 42) == 9);
    std::puts("V37 exact uniform equivalence and query lifetime cache tests passed.");
}
