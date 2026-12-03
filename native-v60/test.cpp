#include "../native-v42/adler.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#ifndef M2V60_NO_ZLIB
#include <zlib.h>
#endif
static uint32_t scalar(uint32_t s,const uint8_t* p,size_t n) {
    uint32_t a=(s&65535)%65521,b=(s>>16)%65521;
    for(size_t i=0;i<n;++i){a=(a+p[i])%65521;b=(b+a)%65521;}
    return (b<<16)|a;
}
int main(){
    std::mt19937 rng(60);
    std::vector<uint8_t> data(65536+64);
    for(auto& x:data)x=static_cast<uint8_t>(rng());
    unsigned cases=0;
    for(unsigned i=0;i<12000;++i){
        if(i==6000)std::fill(data.begin(),data.end(),255);
        if(i==9000)std::fill(data.begin(),data.end(),0);
        const auto n=i<512?i:i%3==0?16384u:i%3==1?5552u+(i%33)-16:rng()%65537u;
        const uint32_t s=(rng()%65521u)<<16 | rng()%65521u;
        const auto* p=data.data()+i%32;
        const auto got=m2v42::adler32(s,p,n);
        assert(got==scalar(s,p,n));
#ifndef M2V60_NO_ZLIB
        assert(got==::adler32(s,p,static_cast<uInt>(n)));
#endif
        const auto k=n/3;
        assert(got==m2v42::adler32(m2v42::adler32(s,p,k),p+k,n-k));
        ++cases;
    }
    assert(m2v42::adler32(0,nullptr,0)==1);
    std::printf("V60: %u exact checksum comparisons, zlib reference (host), split/16 KiB/NMAX/maximum-byte cases passed\n",cases);
}
