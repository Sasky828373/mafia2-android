#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <array>
#include <utility>
namespace m2v51 {
template<std::size_t N> inline void copyFixed(void* dst,const void* src) {
    unsigned char tmp[N];
    std::memcpy(tmp,src,N);
    std::memcpy(dst,tmp,N);
}
inline void move(void* dst,const void* src,std::size_t n) {
    if (!n || dst==src) return;
    switch(n) {
    case 1:copyFixed<1>(dst,src);return;
    case 2:copyFixed<2>(dst,src);return;
    case 4:copyFixed<4>(dst,src);return;
    case 8:copyFixed<8>(dst,src);return;
    case 12:copyFixed<12>(dst,src);return;
    case 16:copyFixed<16>(dst,src);return;
    case 24:copyFixed<24>(dst,src);return;
    case 32:copyFixed<32>(dst,src);return;
    case 48:copyFixed<48>(dst,src);return;
    case 64:copyFixed<64>(dst,src);return;
    default:std::memmove(dst,src,n);return;
    }
}
// All operations require the existing owner's mutex. Cache only stable map
// node addresses; invalidate all matching resource entries before erasure.
template<class State,std::size_t Slots=64> class ShadowHot {
    static_assert(Slots && (Slots&(Slots-1))==0);
    struct Entry { void* object=nullptr; std::uint32_t sub=0; State* value=nullptr; };
    std::array<Entry,Slots> entries{};
    static std::size_t slot(void* object,std::uint32_t sub) {
        const auto a=std::uint64_t(reinterpret_cast<std::uintptr_t>(object));
        const auto h=(a>>4)*0x9e3779b185ebca87ull ^ std::uint64_t(sub)*0xc2b2ae3d27d4eb4full;
        return std::size_t(h^(h>>32)^(h>>17))&(Slots-1);
    }
public:
    template<class Map> State* get(Map& map,void* object,std::uint32_t sub,bool create) {
        auto& e=entries[slot(object,sub)];
        if(e.value && e.object==object && e.sub==sub)return e.value;
        auto it=map.find({object,sub});
        if(it==map.end()) {
            if(!create)return nullptr;
            it=map.try_emplace({object,sub}).first;
        }
        e={object,sub,&it->second};return e.value;
    }
    void forget(void* object) {
        for(auto& e:entries)if(e.object==object)e={};
    }
};
}
