#pragma once
#include <cstdint>
namespace m2vk::work {
// Call only while holding the map's mutex. unordered_map nodes remain stable
// on insertion and rehash. Bump generation on any erase before releasing it.
template<class State>
struct QueryStateHot {
    std::uint64_t epoch = 0;
    std::uint32_t key = 0;
    State* cached = nullptr;

    template<class Map>
    State& get(Map& map, std::uint64_t generation, std::uint32_t guest) {
        if (cached && epoch == generation && key == guest) return *cached;
        auto& state = map[guest];
        epoch = generation;
        key = guest;
        cached = &state;
        return state;
    }
};
}
