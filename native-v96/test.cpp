#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <map>
#include <random>
#include <vector>
int main(){
    constexpr unsigned page=65536;
    m2v96::FreeIndex idx;
    std::map<std::uint32_t,std::uint32_t> ranges;
    for(unsigned i=1;i<2000;i+=2)ranges[i*page]=page;
    idx.activate(ranges);
    std::mt19937 rng(96);
    for(unsigned i=0;i<100000;++i){
        unsigned at=(1+rng()%32767)*page;
        unsigned len=(rng()%2)?(1+rng()%std::min(32u,32768u-at/page))*page:0;
        if(len)ranges[at]=len;else ranges.erase(at);
        idx.set(at,len);
        unsigned need=(1+rng()%40)*page,ref=0;
        for(const auto& r:ranges)if(r.second>=need){ref=r.first;break;}
        assert(idx.first(need)==ref);
    }
    assert(!idx.first(0));assert(!idx.first(1));assert(!idx.first(UINT32_MAX));
    for(unsigned i=0;i<100000;++i){
        std::vector<std::uint8_t> v(16*(rng()%128)+32,0);auto n=(v.size()-32)/16;
        auto off=rng()%16;auto* p=v.data()+off;
        assert(m2v96::zeroRegisters(p,n));
        if(n){p[rng()%(16*n)]=1;assert(!m2v96::zeroRegisters(p,n));}
    }
    std::puts("V96: 100000 exact first-fit index cases and 100000 zero-register checks passed");
}
