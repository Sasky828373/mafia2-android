#pragma once
#include <array>
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2v96 {
// Same first-fit policy as the ordered arena map, with a lazy maximum tree.
class FreeIndex {
    static constexpr unsigned Slots=32768, Page=65536;
    std::array<std::uint16_t,Slots*2> tree{};
    bool active_=false;
public:
    bool active() const {return active_;}
    void set(std::uint32_t addr,std::uint32_t bytes) {
        if(!active_)return;
        auto i=Slots+addr/Page;
        tree[i]=static_cast<std::uint16_t>(bytes/Page);
        while(i>1){i/=2;const auto n=std::max(tree[i*2],tree[i*2+1]);if(n==tree[i])break;tree[i]=n;}
    }
    template<class Map> void activate(const Map& ranges){
        if(active_)return;
        active_=true;
        for(const auto& r:ranges)tree[Slots+r.first/Page]=static_cast<std::uint16_t>(r.second/Page);
        for(unsigned i=Slots-1;i;i--)tree[i]=std::max(tree[i*2],tree[i*2+1]);
    }
    std::uint32_t first(std::uint32_t bytes) const {
        if(!active_ || !bytes || bytes%Page || bytes/Page>tree[1])return 0;
        const auto n=bytes/Page;unsigned i=1;
        while(i<Slots)i=i*2+(tree[i*2]<n);
        return (i-Slots)*Page;
    }
};
inline bool zeroRegisters(const std::uint8_t* p,std::size_t count){
    constexpr std::array<std::uint8_t,256> zero{};
    while(count>=16){if(std::memcmp(p,zero.data(),256))return false;p+=256;count-=16;}
    return !count || !std::memcmp(p,zero.data(),count*16);
}
}
