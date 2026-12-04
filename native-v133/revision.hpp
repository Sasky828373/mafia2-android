#pragma once
#include <algorithm>
#include <cstdint>

namespace m2v133 {
// The caller's revision is an upper bound on all stamps in the same
// register file. A block stamp is the maximum of its sixteen stamps.
// Once either upper bound is reached, further reads cannot affect max.
template<class Stage,class Blocks>
inline std::uint64_t usedRevision(const Stage& stage,const Blocks& blocks,
                                  std::uint64_t ceiling=UINT64_MAX) {
    std::uint64_t revision=0;
    for(auto bits=stage.intRegisters;bits;bits&=bits-1){
        revision=std::max(revision,blocks.ints[__builtin_ctz(bits)]);
        if(revision==ceiling)return revision;
    }
    for(auto bits=stage.boolRegisters;bits;bits&=bits-1){
        revision=std::max(revision,blocks.bools[__builtin_ctz(bits)]);
        if(revision==ceiling)return revision;
    }
    for(auto bits=stage.floatBlocks;bits;bits&=bits-1){
        const auto block=static_cast<unsigned>(__builtin_ctz(bits));
        const auto highest=blocks.floatBlocks[block];
        if(highest<=revision)continue;
        const auto mask=stage.floatRegisters[block];
        if(mask==0xffffu){
            revision=highest;
        }else{
            const auto start=block*Blocks::BlockSize;
            for(auto regs=mask;regs;regs&=regs-1){
                revision=std::max(revision,blocks.floats[start+__builtin_ctz(regs)]);
                if(revision>=highest)break;
            }
        }
        if(revision==ceiling)return revision;
    }
    return revision;
}
}
