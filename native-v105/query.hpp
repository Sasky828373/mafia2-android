#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
namespace m2vk::work {
// All calls remain under the existing query mutex. Map nodes are stable
// until erased; the existing global generation invalidates stale pointers.
template<class State, std::size_t Slots=32>
struct QueryStateHotV105 {
    static_assert(Slots && !(Slots&(Slots-1)));
    struct Entry { std::uint64_t epoch=0; std::uint32_t key=0; State* value=nullptr; };
    std::array<Entry,Slots> entries{};
    template<class Map>
    State& get(Map& map,std::uint64_t generation,std::uint32_t guest) {
        auto hash=guest^(guest>>16);
        hash*=0x7feb352du;
        hash^=hash>>15;
        auto& e=entries[hash&(Slots-1)];
        if(e.value && e.epoch==generation && e.key==guest)return *e.value;
        auto& state=map[guest];
        e={generation,guest,&state};
        return state;
    }
};
}
