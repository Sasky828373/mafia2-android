#include "work.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main(){
    for(unsigned flags=0;flags<32;++flags){
        const auto p=m2v94::policy(flags&1,flags&2,flags&4,flags&8,flags&16);
        assert(p.queryFlush==!(flags&1));
        assert(p.draws==((flags&1)?0u:(flags&2)?256u:(flags&4)?0u:(flags&8)?1024u:(flags&16)?512u:256u));
    }
    assert(!m2v94::scanSpare(false,true,1));
    assert(!m2v94::scanSpare(true,false,1048577));
    assert(m2v94::scanSpare(true,true,16777216));
    assert(!m2v94::scanSpare(true,true,16777217));
    std::mt19937 rng(94);
    std::vector<std::uint8_t> a(4*1024*1024+64),b=a,g=a;
    std::size_t scanned=0,uploaded=0;
    auto scan=[&](const auto* x,const auto* y,std::size_t first,std::size_t end,auto emit){
        scanned+=end-first;
        for(auto p=first;p<end;){auto n=std::min<std::size_t>(256,end-p);if(std::memcmp(x+p,y+p,n))emit(p,p+n);p+=n;}
    };
    auto emit=[&](std::size_t first,std::size_t end){uploaded+=end-first;std::memcpy(g.data()+first,b.data()+first,end-first);};
    for(unsigned i=0;i<256;++i){
        const std::size_t first=rng()%64,n=i%2?1+rng()%8192:1048577+rng()%(3*1024*1024-1);
        a.assign(a.size(),0);b=a;g=a;
        for(unsigned j=0;j<20;++j)b[first+rng()%n]^=1;
        m2v94::spareRange(a.data(),b.data(),first,first+n,scan,emit);
        assert(g==b);
    }
    a.assign(a.size(),0);b=a;g=a;b[100]=1;b[3*1024*1024+20]=1;scanned=uploaded=0;
    m2v94::spareRange(a.data(),b.data(),0,4*1024*1024,scan,emit);
    assert(g==b && scanned==32768 && uploaded==512);
    std::printf("V94: 32 submission profiles; 256 exact spare reconstructions; synthetic 4 MiB -> %zu bytes uploaded, %zu bytes leaf scan\n",uploaded,scanned);
}
