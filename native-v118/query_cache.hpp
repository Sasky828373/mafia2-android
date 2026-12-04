#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace m2v118 {
// Shared under the same mutex as the node-based backing map. Erase
// invalidates exactly the erased key before freeing its node.
template<class State,std::size_t Slots=256>
class QueryCache {
    static_assert(Slots && !(Slots&(Slots-1)));
    struct Entry {State* value=nullptr;std::uint32_t key=0;};
    std::array<Entry,Slots> entries{};
    static std::size_t index(std::uint32_t key){
        auto h=key^(key>>16);h*=0x7feb352du;h^=h>>15;
        return h&(Slots-1);
    }
public:
    State* find(std::uint32_t key)const{
        const auto& e=entries[index(key)];
        return e.key==key?e.value:nullptr;
    }
    template<class Map> State& get(Map& map,std::uint32_t key){
        auto& e=entries[index(key)];
        if(e.value && e.key==key)return *e.value;
        auto& value=map[key];
        e={&value,key};
        return value;
    }
    void forget(std::uint32_t key){
        auto& e=entries[index(key)];
        if(e.key==key)e={};
    }
};
}
