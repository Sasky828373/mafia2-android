#include "cached_uniform.hpp"
#include "../native-v80/register_mask.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(106);
    for(unsigned t=0;t<100000;++t){
        const std::size_t n=1+rng()%4096,offset=t%17;
        std::vector<std::uint8_t> a(n+offset+16),b;
        for(auto& x:a)x=static_cast<std::uint8_t>(rng());
        b=a;
        if(t%5){
            const auto first=rng()%n,last=first+1+rng()%(n-first);
            for(auto j=first;j<last;++j)if(t%3==0||rng()%4==0)b[offset+j]^=1;
            b[offset+first]^=2;
        }
        const bool same=a==b;
        const auto wrote=m2v106::uploadCached(a.data()+offset,b.data()+offset,n,m2vk::work::dirtyRegistersV80);
        assert(a==b && wrote<=n && (wrote==0)==same);
    }
    std::vector<std::uint8_t> a(4096,0),b=a;
    b[1024]=1;b[2048]=2;
    auto n=m2v106::uploadCached(a.data(),b.data(),a.size(),m2vk::work::dirtyRegistersV80);
    assert(a==b&&n==32);
    std::printf("V106: 100000 exact cached uniform updates; sparse example 4096 -> %zu bytes\n",n);
}
