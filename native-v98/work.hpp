#pragma once
#include <array>
#include <cstdint>
namespace m2v98 {
struct MissCache {
    std::array<std::uint32_t,256> entries{};
    static unsigned slot(std::uint32_t t) { return ((t^(t>>13))*0x9e3779b9u)>>24; }
    bool contains(std::uint32_t t) const {return t && entries[slot(t)]==t;}
    void remember(std::uint32_t t) {if(t)entries[slot(t)]=t;}
};
// Called under the same mutex as the condition-variable predicate.
struct WakeGate {
    bool pending=false;
    template<class Notify> void signal(Notify notify) {
        if(!pending){pending=true;notify();}
    }
    void recheck(){pending=false;}
};
}
