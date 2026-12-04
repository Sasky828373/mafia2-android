#include "register_update.hpp"
#include <cassert>
#include <cstdio>
#include <random>
struct Blocks {
    static constexpr unsigned BlockSize=16;
    std::array<std::uint64_t,256> floats{},floatValues{};
    std::array<std::uint64_t,16> floatBlocks{},floatBlockValues{};
};
struct State {
    std::array<std::uint64_t,512> data{};
    Blocks blocks;
    std::uint64_t revision=1;
};
static void original(State& s,const void* src,unsigned start,unsigned count) {
    const auto* in=static_cast<const std::uint8_t*>(src);
    bool changed=false;
    for(unsigned i=0;i<count;++i){
        unsigned r=start+i,b=r/16;
        std::array<std::uint64_t,2> incoming,current;
        std::memcpy(incoming.data(),in+i*16,16);
        std::memcpy(current.data(),s.data.data()+r*2,16);
        if(incoming==current)continue;
        if(!changed)++s.revision;
        s.blocks.floatBlocks[b]=s.revision;
        const auto hash=(incoming[0]*0x9e3779b185ebca87ull)^(incoming[1]*0xc2b2ae3d27d4eb4full);
        const auto tag=(incoming[0]||incoming[1])
            ?(hash^(r+1)*0x9e3779b97f4a7c15ull)*0x94d049bb133111ebull:0;
        s.blocks.floatBlockValues[b]^=s.blocks.floatValues[r]^tag;
        s.blocks.floatValues[r]=tag;
        std::memcpy(s.data.data()+r*2,incoming.data(),16);
        s.blocks.floats[r]=s.revision;
        changed=true;
    }
}
int main(){
    std::mt19937_64 rng(132);
    State a,b;
    std::array<std::uint64_t,512> incoming{};
    for(unsigned n=0;n<100000;++n){
        unsigned start=rng()%257,count=rng()%(257-start);
        for(unsigned j=0;j<count;++j){
            auto mode=rng()%5;
            incoming[j*2]=mode==0?0:mode<=2?a.data[(start+j)*2]:rng();
            incoming[j*2+1]=mode==0?0:mode<=2?a.data[(start+j)*2+1]:rng();
        }
        original(a,incoming.data(),start,count);
        m2v132::updateFloat(b.data.data()+start*2,incoming.data(),start,count,b.revision,b.blocks,b.blocks.floats);
        assert(a.data==b.data&&a.revision==b.revision);
        assert(a.blocks.floats==b.blocks.floats&&a.blocks.floatValues==b.blocks.floatValues);
        assert(a.blocks.floatBlocks==b.blocks.floatBlocks&&a.blocks.floatBlockValues==b.blocks.floatBlockValues);
        if(n%97==0){
            // Exact repeat must not change any revision or content tag.
            auto previous=b.revision;
            m2v132::updateFloat(b.data.data()+start*2,incoming.data(),start,count,b.revision,b.blocks,b.blocks.floats);
            assert(b.revision==previous);
        }
    }
    std::puts("V132: 100000 exact register-bank/metadata comparisons passed");
}
