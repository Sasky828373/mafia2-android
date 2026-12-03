#include "match.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
 std::mt19937 rng(74);unsigned cases=0,fast=0;
 for(unsigned d=1;d<=96;++d)for(unsigned n=0;n<=258;++n)for(unsigned off=0;off<8;++off){
  std::array<std::uint8_t,512> a,b;
  for(auto& c:a)c=static_cast<std::uint8_t>(rng());
  b=a;
  const unsigned p=112+off;
  const bool used=m2v62::repeat48(a.data()+p,d,n);
  assert(used==(n>=96&&(d==3||d==6||d==12||d==24)));
  if(used){for(unsigned j=0;j<n;++j)b[p+j]=b[p+j-d];++fast;}
  assert(a==b);++cases;
 }
 std::printf("V74: %u exact match and guard cases, %u repeat48 matches passed\n",cases,fast);
}
