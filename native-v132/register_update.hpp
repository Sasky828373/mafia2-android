#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2v132 {
// Caller validates range and pointer and performs the existing whole-range
// equality shortcut. Preserve bitwise values (including NaN and signed zero).
template<class Blocks,class Revisions>
inline void updateFloat(void* dst,const void* src,unsigned start,unsigned count,
                        std::uint64_t& revision,Blocks& blocks,Revisions& stamps) {
    static_assert(Blocks::BlockSize==16);
    auto* out=static_cast<std::uint8_t*>(dst);
    const auto* in=static_cast<const std::uint8_t*>(src);
    const auto next=revision+1;
    bool any=false;
    unsigned reg=start,end=start+count;
    while(reg<end){
        const unsigned block=reg/16;
        const unsigned stop=std::min(end,(block+1)*16);
        // Entire unchanged subrange requires no per-register hash work.
        const auto bytes=std::size_t(stop-reg)*16;
        if(stop-reg>=4 && !std::memcmp(out,in,bytes)){
            out+=bytes;in+=bytes;reg=stop;continue;
        }
        bool dirty=false;
        std::uint64_t delta=0;
        for(;reg<stop;++reg,in+=16,out+=16){
            std::array<std::uint64_t,2> incoming,current;
            std::memcpy(incoming.data(),in,16);
            std::memcpy(current.data(),out,16);
            if(incoming==current)continue;
            const auto hash=(incoming[0]*0x9e3779b185ebca87ull)^(incoming[1]*0xc2b2ae3d27d4eb4full);
            const auto tag=(incoming[0]||incoming[1])
                ?(hash^(reg+1)*0x9e3779b97f4a7c15ull)*0x94d049bb133111ebull:0;
            delta^=blocks.floatValues[reg]^tag;
            blocks.floatValues[reg]=tag;
            stamps[reg]=next;
            std::memcpy(out,incoming.data(),16);
            dirty=true;
        }
        if(dirty){
            blocks.floatBlocks[block]=next;
            blocks.floatBlockValues[block]^=delta;
            any=true;
        }
    }
    if(any)revision=next;
}
}
