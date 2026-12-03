#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
namespace m2v102 {
template<class T,std::size_t Sets=128> class LockCache {
    static_assert(Sets && !(Sets&(Sets-1)));
    struct Entry { std::uint32_t key=0; T* value=nullptr; };
    struct Set { Entry recent{},older{}; };
    std::array<Set,Sets> sets{};
public:
    static std::size_t index(std::uint32_t key) {
        key ^= key>>16; key *= 0x7feb352du; key ^= key>>15;
        return key&(Sets-1);
    }
    template<class Resolve> T* get(std::uint32_t key,Resolve resolve) {
        auto& s=sets[index(key)];
        if(s.recent.value && s.recent.key==key)return s.recent.value;
        if(s.older.value && s.older.key==key){auto old=s.recent;s.recent=s.older;s.older=old;return s.recent.value;}
        T* p=resolve(key);
        if(p){s.older=s.recent;s.recent={key,p};}
        return p;
    }
};
// Only for a single registration of self. This is equivalent to the
// original swap-and-pop if the matching node is already last.
template<class List,class T> bool popLast(List& list,T* self) {
    if(list.empty() || list.back()!=self)return false;
    list.pop_back();return true;
}
}
