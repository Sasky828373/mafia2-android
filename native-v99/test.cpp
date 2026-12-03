#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <array>
#include <limits>
int main(){
    std::mt19937 rng(99);
    for(unsigned i=0;i<100000;++i){
        const int count=int(rng()%67)-2;
        std::array<float,64> sums{};
        for(auto& x:sums){const unsigned t=rng()%10;x=t==0?std::numeric_limits<float>::quiet_NaN():t==1?-1.f:t==2?-0.f:1.f;}
        bool ref=true;for(int j=0;j<count;++j)if(!(0.f<=sums[j]))ref=false;
        unsigned at=0;
        const auto result=m2v99::allUntilOutside(count,[&]{bool pass=true;for(unsigned j=0;j<4;++j)pass &= 0.f<=sums[at++];return pass;},[&]{return 0.f<=sums[at++];});
        assert(result==ref);assert(at<=unsigned(count>0?count:0));
    }
    unsigned visited=0;
    auto result=m2v99::allUntilOutside(32,[&]{visited+=4;return false;},[&]{++visited;return false;});
    assert(!result&&visited==4);
    std::printf("V99: 100000 exact predicate cases; first group rejects: %u/32 plane evaluations\n",visited);
}
