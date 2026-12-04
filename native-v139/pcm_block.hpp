#pragma once
#include <cstdint>
namespace m2v139 {
// Only exact integer steps and a strictly interior endpoint qualify.
// All intermediate sums are exactly representable in binary64.
inline bool interior(double pos,double step,std::uint32_t bytes,
                     std::uint32_t frameBytes,int frames,std::uint32_t& begin) {
    if(!frameBytes || frames<=0 || !(pos>=0.0 && pos<double(bytes)) ||
       step!=double(frameBytes)) return false;
    const auto at=static_cast<std::uint32_t>(pos);
    if(double(at)!=pos) return false;
    const auto end=std::uint64_t(at)+std::uint64_t(frameBytes)*std::uint32_t(frames);
    if(end>=bytes) return false;
    begin=at;
    return true;
}
template<class Sample>
inline bool mixInterior(float* out,int frames,double& pos,double step,
                        std::uint32_t bytes,std::uint32_t frameBytes,Sample sample) {
    std::uint32_t at;
    if(!interior(pos,step,bytes,frameBytes,frames,at))return false;
    for(int i=0;i<frames;++i,at+=frameBytes)sample(out+2*i,at);
    pos=double(at);
    return true;
}
}
