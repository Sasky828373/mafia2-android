#include "work.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
static std::mt19937 rng(100);
template<unsigned C,unsigned B> void testPCM(){
    std::array<std::uint8_t,1024> mem{};
    for(auto& x:mem)x=static_cast<std::uint8_t>(rng());
    for(unsigned i=0;i<25000;++i){
        const auto pos=static_cast<std::uint32_t>(rng()%1000),data=static_cast<std::uint32_t>(rng()%8);
        const float gl=float(int(rng()%2049)-1024)/512.f,gr=float(int(rng()%2049)-1024)/512.f;
        float a[2]={float(int(rng()%1000)-500)/512.f,float(int(rng()%1000)-500)/512.f},b[2]={a[0],a[1]};
        std::vector<unsigned> ar,br;
        auto rd8=[&](unsigned x){ar.push_back(x);return mem[x];};
        auto rd16=[&](unsigned x){ar.push_back(x);std::uint16_t v;std::memcpy(&v,mem.data()+x,2);return v;};
        auto ref=[&](unsigned ch){if(C==1)ch=0;unsigned off=pos/(C*(B/8))*(C*(B/8));if(B==8)return(float(rd8(data+off+ch))-128.f)/128.f;return float(static_cast<std::int16_t>(rd16(data+off+2*ch)))/32768.f;};
        a[0]+=ref(0)*gl;a[1]+=ref(1)*gr;br=ar;ar.clear();
        m2v100::mixSample<C,B>(b,pos,data,gl,gr,rd8,rd16);
        assert(!std::memcmp(a,b,sizeof a)&&ar==br);
    }
}
int main(){
    testPCM<1,8>();testPCM<2,8>();testPCM<1,16>();testPCM<2,16>();
    m2v100::LiveSlots live;std::vector<bool> slots(1,false);
    for(unsigned i=0;i<20000;++i){
        if(slots.size()==1 || rng()%2){live.append(static_cast<unsigned>(slots.size()));slots.push_back(true);}
        else {auto id=1+rng()%(slots.size()-1);slots[id]=false;live.erase(id);}
        std::vector<std::uint32_t> ref;for(unsigned j=1;j<slots.size();++j)if(slots[j])ref.push_back(j);assert(live.ordered()==ref);
    }
    m2v100::LiveSlots few;for(unsigned i=1;i<=10000;++i){few.append(i);if(i<=9970)few.erase(i);}assert(few.ordered().size()==30);
    std::puts("V100: 100000 exact PCM sample and guest-read cases, 20000 ordered live-slot mutations; sparse example 10000 -> 30 entries");
}
