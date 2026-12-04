#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace m2key {
// Compile-time ordered adjacency lists. Duplicate Windows key/scan codes
// keep all SDL scancodes, including generic modifiers and Pause/NumLock.
template<std::size_t Domain,std::size_t N>
struct Index {
    static_assert(N<UINT16_MAX);
    static constexpr std::uint16_t end=static_cast<std::uint16_t>(N);
    std::array<std::uint16_t,Domain> head{};
    std::array<std::uint16_t,N> next{};
    template<class Key,class Code>
    constexpr Index(const Key (&keys)[N],Code code) {
        for(auto& h:head)h=end;
        for(std::size_t i=N;i>0;--i){
            const auto idx=static_cast<std::size_t>(code(keys[i-1]));
            next[i-1]=end;
            if(idx<Domain){
                next[i-1]=head[idx];
                head[idx]=static_cast<std::uint16_t>(i-1);
            }
        }
    }
    constexpr std::uint16_t first(std::size_t code) const {
        return code<Domain?head[code]:end;
    }
    template<class Pred>
    constexpr bool any(std::size_t code,Pred pred) const {
        for(auto i=first(code);i!=end;i=next[i])if(pred(i))return true;
        return false;
    }
};
}
