#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace m2v106 {
// The caller must own a completed, currently unused slot in a CPU-cached
// mapping. Never read a write-combined or in-flight GPU allocation.
template<class Mask>
inline std::size_t uploadCached(std::uint8_t* dst,const std::uint8_t* src,std::size_t bytes,Mask mask64) {
    if(!bytes || !std::memcmp(dst,src,bytes))return 0;
    struct Range {std::size_t first,end;};
    std::array<Range,32> ranges;
    std::size_t count=0,dirty=0;
    auto dense=[&](std::size_t first){
        if(count)first=ranges[0].first;
        auto end=bytes;
        // The beginning is already proven dirty. Trim only equal suffixes.
        if(end&15u){
            const auto tail=end&~std::size_t(15);
            if(tail>first && !std::memcmp(dst+tail,src+tail,end-tail))end=tail;
        }
        if(!(end&15u)){
            while(end-first>64 && !std::memcmp(dst+end-64,src+end-64,64))end-=64;
            while(end-first>16 && !std::memcmp(dst+end-16,src+end-16,16))end-=16;
        }
        std::memcpy(dst+first,src+first,end-first);
        return end-first;
    };
    for(std::size_t line=0;line<bytes;line+=64){
        if(!(line&255u) && bytes-line>=256 && !std::memcmp(dst+line,src+line,256)){
            line+=192;continue;
        }
        const auto len=std::min<std::size_t>(64,bytes-line);
        unsigned mask=0;
        if(len==64)mask=mask64(dst+line,src+line);
        else for(std::size_t j=0;j<len;j+=16)
            if(std::memcmp(dst+line+j,src+line+j,std::min<std::size_t>(16,len-j)))mask|=1u<<(j/16);
        while(mask){
            auto j=static_cast<unsigned>(__builtin_ctz(mask));
            mask&=mask-1;
            const auto first=line+16*j,end=std::min(first+16,bytes);
            dirty+=end-first;
            if(dirty>bytes/2)return dense(first);
            if(count&&ranges[count-1].end==first)ranges[count-1].end=end;
            else{
                if(count==ranges.size())return dense(first);
                ranges[count++]={first,end};
            }
        }
    }
    for(std::size_t i=0;i<count;++i)
        std::memcpy(dst+ranges[i].first,src+ranges[i].first,ranges[i].end-ranges[i].first);
    return dirty;
}
}
