#include "register_mask.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
 std::mt19937 rng(80);unsigned cases=0;
 for(unsigned off=0;off<32;++off)for(unsigned mask=0;mask<16;++mask)for(unsigned rep=0;rep<128;++rep){
  std::array<std::uint8_t,96> a,b;
  for(auto& c:a)c=static_cast<std::uint8_t>(rng());
  b=a;
  for(unsigned k=0;k<4;++k)if(mask&(1u<<k))b[off+16*k+rng()%16]^=static_cast<std::uint8_t>(1+rng()%255);
  assert(m2vk::work::dirtyRegistersV80(a.data()+off,b.data()+off)==mask);++cases;
 }
 std::printf("V80: %u exact register mask cases passed\n",cases);
}
