#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>
namespace m2v100 {
// Ordinary mono/stereo PCM has power-of-two frame widths. Keep the
// original byte cursor and sample conversion; specialize only format.
template<unsigned Channels,unsigned Bits,class Read8,class Read16>
inline void mixSample(float* out,std::uint32_t pos,std::uint32_t data,
                      float gl,float gr,Read8 read8,Read16 read16) {
    static_assert((Channels==1 || Channels==2) && (Bits==8 || Bits==16));
    constexpr std::uint32_t bytes=Channels*(Bits/8);
    const auto at=data+(pos&~(bytes-1));
    const auto sample=[&](unsigned channel) {
        const auto addr=at+(Channels==1?0:channel)*(Bits/8);
        if constexpr(Bits==8)return (float(read8(addr))-128.0f)/128.0f;
        else return float(static_cast<std::int16_t>(read16(addr)))/32768.0f;
    };
    // Two reads, in original order, even for mono: preserve guest access.
    out[0]+=sample(0)*gl;
    out[1]+=sample(1)*gr;
}
class LiveSlots {
    std::vector<std::uint32_t> ids;
public:
    void append(std::uint32_t index){ids.push_back(index);}
    void erase(std::uint32_t index){auto it=std::lower_bound(ids.begin(),ids.end(),index);if(it!=ids.end()&&*it==index)ids.erase(it);}
    const auto& ordered()const{return ids;}
};
}
