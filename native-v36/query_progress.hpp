#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace m2vk::work {

// Slot indices stay stable through every submission of a recording.
template <std::size_t EarlyParts>
struct QueryProgress {
    std::uint32_t submitted = 0;
    std::uint32_t collected = 0;
    std::array<std::uint32_t, EarlyParts> earlyEnds{};
    std::size_t nextEarly = 0;

    template <class Ready, class Collect>
    void pollEarly(std::size_t parts, Ready ready, Collect collect) {
        while (nextEarly < parts) {
            const auto end = earlyEnds[nextEarly];
            if (end > collected) {
                if (!ready(nextEarly))
                    return;
                collect(collected, end);
                collected = end;
            }
            ++nextEarly;
        }
    }

    template <class Collect>
    void complete(Collect collect) {
        if (collected < submitted)
            collect(collected, submitted);
        *this = {};
    }
};

}
