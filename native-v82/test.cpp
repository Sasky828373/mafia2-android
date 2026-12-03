#include "prefix.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(82);
    for(unsigned i=0;i<100000;++i){
        const std::size_t bytes=1+rng()%129,n=1+rng()%257,off=i%17,end=rng()%(n+1);
        std::vector<unsigned char> a(off+n*bytes+16),b;
        for(auto& c:a)c=static_cast<unsigned char>(rng());
        b=a;
        for(unsigned j=0;j<i%7;++j)b[off+rng()%(n*bytes)]^=1;
        if(i%5==0 && end)b[off+(i%end)*bytes+bytes-1]^=1;
        if(i%13==0)b=a;
        std::size_t expect=0;
        while(expect<end&&!std::memcmp(a.data()+off+expect*bytes,b.data()+off+expect*bytes,bytes))++expect;
        assert(m2vk::work::firstChangedUnitV82(a.data()+off,b.data()+off,end,bytes)==expect);
    }
    assert(m2vk::work::firstChangedUnitV82(nullptr,nullptr,0,4)==0);
    assert(m2vk::work::firstChangedUnitV82(nullptr,nullptr,5,0)==5);
    std::puts("V82: 100000 exact prefix searches passed");
}
