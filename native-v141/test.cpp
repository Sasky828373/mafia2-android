#include "v141_bool_pack.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(141);
    std::array<std::uint8_t,4*65+16> src{};
    std::array<std::uint8_t,16*65+16> dst{},expected{};
    for(unsigned t=0;t<20000;++t){
        auto n=rng()%66,so=rng()%16,doo=rng()%16;
        src.fill(0);dst.fill(0xa5);expected.fill(0xa5);
        for(unsigned j=0;j<n;++j){
            std::uint32_t v=j%4==0?0u:std::uint32_t(rng());
            std::memcpy(src.data()+so+4*j,&v,4);
            const std::uint32_t e[4]={v?1u:0u,0,0,0};
            std::memcpy(expected.data()+doo+16*j,e,16);
        }
        assert(m2v141::normalize<false>(src.data()+so,n,dst.data()+doo,nullptr));
        assert(dst==expected);
        assert(m2v141::normalize<true>(src.data()+so,n,nullptr,dst.data()+doo));
        if(n){
            dst[doo+rng()%(16*n)]^=1;
            assert(!m2v141::normalize<true>(src.data()+so,n,nullptr,dst.data()+doo));
        }
    }
    std::puts("V141: 20000 exact bool blocks, misalignment, padding, tails and mismatch tests");
}
