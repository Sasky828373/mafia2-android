#include "adler.hpp"
#include "v35_inflate.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#ifndef M2V42_NO_ZLIB
#include <zlib.h>
#endif
static uint32_t scalar(uint32_t s,const uint8_t* p,size_t n) {
    uint32_t a=s&65535,b=s>>16;
    for(size_t i=0;i<n;++i) { a=(a+p[i])%65521;b=(b+a)%65521; }
    return (b<<16)|a;
}
int main() {
    std::mt19937 rng(4203);
    std::vector<uint8_t> data(65536+32);
    for(auto& x:data)x=static_cast<uint8_t>(rng());
    for(unsigned i=0;i<12000;++i) {
        const size_t n=i<512 ? i : rng()%65537;
        const auto off=i%16;
        const uint32_t s=(rng()%65521u)<<16 | rng()%65521u;
        const auto got=m2v42::adler32(s,data.data()+off,n);
        assert(got==scalar(s,data.data()+off,n));
#ifndef M2V42_NO_ZLIB
        assert(got==::adler32(s,data.data()+off,static_cast<uInt>(n)));
#endif
        const auto split=n/3;
        assert(got==m2v42::adler32(m2v42::adler32(s,data.data()+off,split),
                                    data.data()+off+split,n-split));
    }
    for(unsigned d=1;d<=32;++d)for(unsigned n=3;n<=258;++n) {
        std::vector<uint8_t> a(d+n+2),b;
        for(unsigned j=0;j<d;++j)a[j]=uint8_t(rng());
        a[d+n]=0xae;a[d+n+1]=0x57;b=a;
        for(unsigned j=0;j<n;++j)b[d+j]=b[j];
        m2inflate35::copyMatch(a.data()+d,d,n);
        assert(a==b);
    }
    // Compare refill to the exact old bytewise loop for every initial
    // bit count and partial-input length. No speculative consumption.
    for(unsigned bits=0;bits<=23;++bits)for(unsigned need=0;need<=15;++need)
        for(unsigned len=0;len<=4;++len) {
            const uint8_t input[]={0xa5,0x39,0xfe,0x72};
            uint32_t h=0x5aa5a5u&((1u<<bits)-1);
            m2inflate35::Cursor c{input,len,h,bits};
            const uint8_t* p=input;unsigned left=len,k=bits;
            while(k<need&&left){h|=uint32_t(*p++)<<k;--left;k+=8;}
            assert(c.ensure(need)==(k>=need));
            assert(c.input==p&&c.remaining==left&&c.bits==k&&c.hold==h);
        }
    std::puts("V42: 12000 Adler checks, 8192 LZ-copy cases and 1920 refill cases passed");
}
