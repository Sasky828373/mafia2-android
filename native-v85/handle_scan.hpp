#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace m2v85 {
// Used only under the handle-table lock. A close must invalidate its block.
class FullHandleBlocks {
    static constexpr std::uint32_t Block=64, Tracked=65536;
    std::array<std::uint64_t,Tracked/Block/64> full{};
    bool known(std::uint32_t i) const {
        return i<Tracked && (full[i/Block/64] & (std::uint64_t(1)<<(i/Block%64)));
    }
    void mark(std::uint32_t i) {
        if(i<Tracked)full[i/Block/64]|=std::uint64_t(1)<<(i/Block%64);
    }
public:
    void invalidate(std::uint32_t i) {
        if(i<Tracked)full[i/Block/64]&=~(std::uint64_t(1)<<(i/Block%64));
    }
    template<class Occupied>
    std::uint32_t find(std::uint32_t i,std::uint32_t used,Occupied occupied) {
        while(i<used) {
            if(i%Block==0 && used-i>=Block && i<Tracked) {
                if(known(i)){i+=Block;continue;}
                const auto start=i, end=i+Block;
                while(i<end && occupied(i))++i;
                if(i!=end)return i;
                mark(start);
            } else {
                if(!occupied(i))return i;
                ++i;
            }
        }
        return i;
    }
};
inline bool largeDynamicSpare(bool enabled,std::size_t size,std::size_t dirty) {
    return enabled && size>1024*1024 && size<=16*1024*1024 && dirty<=size/4;
}
}
