#include "handle_scan.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main(){
    m2v85::FullHandleBlocks scan;
    std::vector<unsigned char> live(70000,1);
    unsigned reads=0;
    auto occupied=[&](auto i){++reads;return live[i]!=0;};
    assert(scan.find(0,65536,occupied)==65536 && reads==65536);
    reads=0;
    assert(scan.find(0,65536,occupied)==65536 && reads==0);
    live[32770]=0;scan.invalidate(32770);
    assert(scan.find(0,65536,occupied)==32770 && reads==3);
    live[32770]=1;
    std::mt19937 rng(85);
    for(unsigned n=0;n<100000;++n){
        const auto i=static_cast<std::uint32_t>(rng()%live.size());
        live[i]^=1; if(!live[i])scan.invalidate(i);
        const auto start=static_cast<std::uint32_t>(rng()%live.size());
        const auto used=start+static_cast<std::uint32_t>(rng()%(live.size()-start+1));
        const auto ref=std::find(live.begin()+start,live.begin()+used,0)-live.begin();
        assert(scan.find(start,used,occupied)==ref);
    }
    assert(!m2v85::largeDynamicSpare(false,4*1024*1024,1));
    assert(m2v85::largeDynamicSpare(true,16*1024*1024,4*1024*1024));
    assert(!m2v85::largeDynamicSpare(true,16*1024*1024,4*1024*1024+1));
    assert(!m2v85::largeDynamicSpare(true,16*1024*1024+1,1));
    std::puts("V85: 100000 handle searches, dense-block skip and spare bounds passed");
}
