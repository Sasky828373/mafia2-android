#include "revision.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
template<unsigned N>
struct Bank {
    std::array<std::uint64_t,N> data{};
    mutable unsigned reads=0;
    std::uint64_t operator[](unsigned i)const{++reads;return data[i];}
};
struct Blocks {
    static constexpr unsigned BlockSize=16;
    Bank<256> floats;
    Bank<16> ints,bools,floatBlocks;
};
struct Stage {
    std::uint16_t intRegisters=0,boolRegisters=0;
    std::uint32_t floatBlocks=0;
    std::array<std::uint16_t,16> floatRegisters{};
};
std::uint64_t reference(const Stage& s,const Blocks& b){
    std::uint64_t r=0;
    for(unsigned i=0;i<16;++i){
        if(s.intRegisters&(1u<<i))r=std::max(r,b.ints.data[i]);
        if(s.boolRegisters&(1u<<i))r=std::max(r,b.bools.data[i]);
        if(s.floatBlocks&(1u<<i)){
            for(unsigned j=0;j<16;++j)
                if(s.floatRegisters[i]&(1u<<j))r=std::max(r,b.floats.data[16*i+j]);
        }
    }
    return r;
}
int main(){
    std::mt19937_64 rng(133);
    for(unsigned n=0;n<100000;++n){
        Blocks b; Stage s;
        const std::uint64_t ceiling=1+rng()%10000;
        for(auto& x:b.ints.data)x=rng()%(ceiling+1);
        for(auto& x:b.bools.data)x=rng()%(ceiling+1);
        for(unsigned i=0;i<16;++i){
            s.floatRegisters[i]=static_cast<std::uint16_t>(rng());
            if(s.floatRegisters[i])s.floatBlocks|=1u<<i;
            for(unsigned j=0;j<16;++j){
                auto& v=b.floats.data[i*16+j];
                v=(rng()%3==0)?ceiling:rng()%(ceiling+1);
                b.floatBlocks.data[i]=std::max(b.floatBlocks.data[i],v);
            }
        }
        s.intRegisters=static_cast<std::uint16_t>(rng());
        s.boolRegisters=static_cast<std::uint16_t>(rng());
        const auto expected=reference(s,b);
        assert(m2v133::usedRevision(s,b,ceiling)==expected);
        assert(m2v133::usedRevision(s,b)==expected);
    }
    // Aligned constant update: all fifteen requested registers in each
    // partial block have the newest stamp, so the first proves the max.
    Blocks b;Stage s;
    s.floatBlocks=0xffffu;
    s.floatRegisters.fill(0x7fffu);
    b.floats.data.fill(42);
    b.floatBlocks.data.fill(42);
    assert(m2v133::usedRevision(s,b,42)==42);
    assert(b.floats.reads==1&&b.floatBlocks.reads==1);
    // Latest stamp in an excluded register must not cause false equality.
    b.floats.data.fill(7);
    for(unsigned i=0;i<16;++i)b.floats.data[i*16+15]=42;
    assert(m2v133::usedRevision(s,b,42)==7);
    // Empty masks remain zero.
    assert(m2v133::usedRevision(Stage{},b,42)==0);
    std::puts("V133: 100000 exact revision comparisons plus maximum, excluded-register and empty-mask checks passed");
}
