#include "match.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(62);
    unsigned checked=0,used=0;
    for(unsigned d=1;d<=96;++d)for(unsigned n=0;n<=258;++n)for(unsigned off=0;off<8;++off){
        std::array<std::uint8_t,512> a,b;
        for(auto& c:a)c=static_cast<std::uint8_t>(rng());
        b=a;
        const unsigned p=112+off;
        const bool changed=m2v62::repeat32(a.data()+p,d,n);
        assert(changed==(n>=64&&(d==2||d==4||d==8||d==16||d==32)));
        if(changed){for(unsigned j=0;j<n;++j)b[p+j]=b[p+j-d];++used;}
        assert(a==b);
        ++checked;
    }
    std::printf("V62: %u exact match/guard cases, %u fast-path cases passed\n",checked,used);
}
