#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace m2v116 {
constexpr bool canDelta(bool oldLayout,bool cached,std::size_t validBytes,std::size_t requested){
    return oldLayout && cached && requested>=16 && requested<=4096 && validBytes>=requested;
}
// For an already retired, initialized slot. The caller provides either a
// CPU shadow or host-cached mapping. No reads from uncached GPU memory.
inline std::size_t upload(std::uint8_t* dst,std::uint8_t* shadow,const std::uint8_t* next,std::size_t n){
    if(!n || !std::memcmp(shadow,next,n))return 0;
    std::size_t first=n,written=0;
    const auto flush=[&](std::size_t end){
        if(first==n)return;
        std::memcpy(dst+first,next+first,end-first);
        if(dst!=shadow)std::memcpy(shadow+first,next+first,end-first);
        written+=end-first;first=n;
    };
    for(std::size_t i=0;i<n;i+=16){
        if(std::memcmp(shadow+i,next+i,std::min<std::size_t>(16,n-i))){
            if(first==n)first=i;
        }else flush(i);
    }
    flush(n);
    return written;
}
enum class Match { unavailable, different, equal };
// Literal offsets from the translator are relative to the complete packed
// register stream. Never infer equality from a hash or a revision alone.
// Equal results require every non-literal byte and final literal to match.
template<class Stage,class Banks>
Match literalMatch(const Stage& stage,const Banks& banks,const std::uint8_t* previous,unsigned scalarBank){
    if(stage.literals.empty() || !previous || !stage.uniformBytes)return Match::unavailable;
    std::size_t total=0,last=0;
    bool initial=true;
    for(const auto& l:stage.literals){
        const std::size_t at=l.offset;
        if((at&15u) || at>stage.uniformBytes || stage.uniformBytes-at<16 || (!initial && at<last))
            return Match::unavailable;
        initial=false;last=at;
    }
    for(const auto& u:stage.uniforms){
        if(u.bank>=banks.size() || total>stage.uniformBytes ||
           u.count>(stage.uniformBytes-total)/16)return Match::unavailable;
        total+=std::size_t(u.count)*16;
    }
    if(total!=stage.uniformBytes)return Match::unavailable;
    std::size_t pos=0,li=0;
    constexpr std::array<std::uint8_t,256> zero{};
    for(const auto& u:stage.uniforms){
        const auto& bank=banks[u.bank];
        const bool scalar=u.bank==scalarBank;
        const std::size_t stride=scalar?4:16,count=bank.size/stride;
        const std::size_t available=bank.data && u.first<count?
            std::min<std::size_t>(u.count,count-u.first):0;
        const auto* src=static_cast<const std::uint8_t*>(bank.data);
        std::size_t j=0;
        while(j<u.count){
            const auto offset=pos+j*16;
            if(li<stage.literals.size() && stage.literals[li].offset==offset){
                // If a translator emits duplicate overlays, the last wins,
                // exactly as the original packUniforms loop.
                auto lastLiteral=li++;
                while(li<stage.literals.size() && stage.literals[li].offset==offset)lastLiteral=li++;
                if(std::memcmp(previous+offset,stage.literals[lastLiteral].value.data(),16))
                    return Match::different;
                ++j;continue;
            }
            auto end=std::size_t(u.count);
            if(li<stage.literals.size() && stage.literals[li].offset<pos+end*16)
                end=(stage.literals[li].offset-pos)/16;
            if(end<=j)return Match::unavailable;
            auto stop=std::min(end,available);
            if(j<stop){
                if(scalar){
                    for(;j<stop;++j){
                        std::uint32_t value;
                        std::memcpy(&value,src+(std::size_t(u.first)+j)*4,4);
                        const std::uint32_t expected[4]={value!=0?1u:0u,0,0,0};
                        if(std::memcmp(previous+pos+j*16,expected,16))return Match::different;
                    }
                }else{
                    if(std::memcmp(previous+pos+j*16,src+(std::size_t(u.first)+j)*16,(stop-j)*16))
                        return Match::different;
                    j=stop;
                }
            }
            while(j<end){
                const auto n=std::min<std::size_t>(16,end-j);
                if(std::memcmp(previous+pos+j*16,zero.data(),n*16))return Match::different;
                j+=n;
            }
        }
        pos+=std::size_t(u.count)*16;
    }
    return li==stage.literals.size()?Match::equal:Match::unavailable;
}
}
