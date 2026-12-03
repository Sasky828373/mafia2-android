#include "dense_range.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(92);
    for(unsigned i=0;i<100000;++i){
        const std::size_t n=1+rng()%4096, offset=i%17;
        std::vector<std::uint8_t> a(n+offset+16),b,g;
        for(auto& x:a)x=static_cast<std::uint8_t>(rng());
        b=a;g=a;
        const auto begin=rng()%n,end=begin+1+rng()%(n-begin);
        for(auto j=begin;j<end;++j)if(i%3==0 || rng()%4==0)b[offset+j]^=1;
        b[offset+begin]^=2;
        std::size_t first=0,last=n;
        while(first<n && a[offset+first]==b[offset+first])++first;
        while(last>first && a[offset+last-1]==b[offset+last-1])--last;
        first&=~std::size_t(15);
        const auto exactEnd=std::min(n,(last+15)&~std::size_t(15));
        const auto written=m2vk::work::uploadDenseRangeV92(g.data()+offset,a.data()+offset,b.data()+offset,n,first);
        assert(a==b && g==b && written==exactEnd-first);
    }
    std::vector<std::uint8_t> a(4096,0),b=a,g=a;
    std::fill(b.begin()+512,b.begin()+3584,1);
    auto n=m2vk::work::uploadDenseRangeV92(g.data(),a.data(),b.data(),b.size(),512);
    assert(n==3072 && a==b && g==b);
    std::printf("V92: 100000 exact dense range cases; example 4096 -> %zu bytes\n",n);
}
