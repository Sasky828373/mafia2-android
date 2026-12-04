#pragma once
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>
namespace m2v131 {
struct Span {
    std::uint32_t bank,first,count,offset;
};
struct Plan {
    std::uint32_t bytes=0;
    std::vector<Span> spans;
    std::vector<std::uint8_t> constants;
};
// The shader layout and its literal values are immutable after translation.
// The plan is bounded to common uniform slots (<=4 KiB); unsupported
// layouts, disabled stages and oversized blocks retain the original code.
template<class Stage>
Plan build(const Stage& stage,unsigned scalarBank) {
    Plan p;
    const auto n=std::size_t(stage.uniformBytes);
    if(!n || n>4096 || n%16 || scalarBank>=3)return p;
    bool useful=!stage.literals.empty();
    for(const auto& u:stage.uniforms)useful|=u.bank==scalarBank;
    if(!useful)return p;
    std::array<int,256> literal;
    literal.fill(-1);
    for(std::size_t i=0;i<stage.literals.size();++i){
        const auto offset=std::size_t(stage.literals[i].offset);
        if(offset%16 || offset>=n || i>2147483647u)return {};
        literal[offset/16]=static_cast<int>(i); // last overlay wins
    }
    const auto add=[&](unsigned bank,unsigned first,unsigned count,unsigned offset) {
        if(!count)return;
        if(!p.spans.empty()){
            auto& prev=p.spans.back();
            if(prev.bank==bank && prev.first+prev.count==first &&
               prev.offset+prev.count*16==offset){
                prev.count+=count;return;
            }
        }
        p.spans.push_back({bank,first,count,offset});
    };
    unsigned pos=0;
    for(const auto& u:stage.uniforms) {
        if(u.bank>=3 || u.first>8192 || u.count>8192-u.first ||
           pos>n || u.count>(n-pos)/16)return {};
        unsigned j=0;
        while(j<u.count){
            unsigned offset=pos+j*16;
            int idx=literal[offset/16];
            if(idx>=0){
                const auto& value=stage.literals[static_cast<std::size_t>(idx)].value;
                const auto* raw=reinterpret_cast<const std::uint8_t*>(value.data());
                const unsigned first=static_cast<unsigned>(p.constants.size()/16);
                p.constants.insert(p.constants.end(),raw,raw+16);
                add(3,first,1,offset);
                ++j;
            }else{
                unsigned end=j+1;
                while(end<u.count && literal[(pos+end*16)/16]<0)++end;
                add(u.bank,u.first+j,end-j,offset);
                j=end;
            }
        }
        pos+=u.count*16;
    }
    if(pos!=n)return {};
    p.bytes=static_cast<std::uint32_t>(n);
    return p;
}
inline bool zeroMatch(const std::uint8_t* src,std::size_t bytes){
    static constexpr std::array<std::uint8_t,256> zero{};
    while(bytes){
        const auto n=std::min(bytes,zero.size());
        if(std::memcmp(src,zero.data(),n))return false;
        src+=n;bytes-=n;
    }
    return true;
}
template<bool Compare,class Banks>
inline bool execute(const Plan& p,const Banks& banks,unsigned scalarBank,
                    std::uint8_t* out,const std::uint8_t* previous){
    for(const auto& span:p.spans){
        auto* dst=Compare?nullptr:out+span.offset;
        const auto* old=Compare?previous+span.offset:nullptr;
        if(span.bank==3){
            const auto* source=p.constants.data()+std::size_t(span.first)*16;
            const auto len=std::size_t(span.count)*16;
            if constexpr(Compare){if(std::memcmp(old,source,len))return false;}
            else std::memcpy(dst,source,len);
            continue;
        }
        const auto& bank=banks[span.bank];
        const bool scalar=span.bank==scalarBank;
        const std::size_t stride=scalar?4:16,count=bank.size/stride;
        const auto available=bank.data && span.first<count?
            std::min<std::size_t>(span.count,count-span.first):0;
        if(available){
            const auto* src=static_cast<const std::uint8_t*>(bank.data)+std::size_t(span.first)*stride;
            if(scalar){
                for(std::size_t i=0;i<available;++i){
                    std::uint32_t value;
                    std::memcpy(&value,src+i*4,4);
                    const std::uint32_t expected[4]={value!=0?1u:0u,0,0,0};
                    if constexpr(Compare){if(std::memcmp(old+i*16,expected,16))return false;}
                    else std::memcpy(dst+i*16,expected,16);
                }
            }else{
                if constexpr(Compare){if(std::memcmp(old,src,available*16))return false;}
                else std::memcpy(dst,src,available*16);
            }
        }
        const auto missing=(span.count-available)*16;
        if(missing){
            if constexpr(Compare){if(!zeroMatch(old+available*16,missing))return false;}
            else std::memset(dst+available*16,0,missing);
        }
    }
    return true;
}
}
