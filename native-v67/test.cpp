#include "v67_scan.hpp"
#include <random>
#include <vector>
#include <cassert>
#include <cstdio>
#include <algorithm>
using namespace m2vk::work;
int main(){
 std::mt19937 rng(67);unsigned long long cases=0;
 for(auto unit:{4u,8u,16u})for(unsigned n=1;n<=64;++n)for(unsigned diff=0;diff<=n;++diff){
  std::vector<unsigned char>a(n*unit+3),b=a;
  if(diff<n)b[3+diff*unit+rng()%unit]=1;
  for(unsigned k=0;k<=n;++k){
   assert(firstChangedUnit(a.data()+3,b.data()+3,k,unit)==std::min(diff,k));
   assert(lastChangedUnit(a.data()+3,b.data()+3,k,n,unit)==(diff<n&&diff>=k?diff+1:k));++cases;
  }
 }
 for(unsigned i=0;i<100000;++i){
  const unsigned unit=4u<<(i%3),n=1+rng()%1024,off=i%17;
  std::vector<unsigned char>a(n*unit+off),b;
  for(auto& c:a)c=static_cast<unsigned char>(rng());
  b=a;
  for(unsigned j=0;j<i%23;++j)b[off+rng()%(n*unit)]^=1;
  unsigned begin=rng()%(n+1),end=rng()%(n+1),l=end,r=begin;
  for(unsigned j=0;j<end;++j)if(std::memcmp(a.data()+off+j*unit,b.data()+off+j*unit,unit)){l=j;break;}
  for(unsigned j=begin;j<n;++j)if(std::memcmp(a.data()+off+j*unit,b.data()+off+j*unit,unit))r=j+1;
  assert(firstChangedUnit(a.data()+off,b.data()+off,end,unit)==l);
  assert(lastChangedUnit(a.data()+off,b.data()+off,begin,n,unit)==r);++cases;
 }
 printf("V67: %llu exact range cases passed\n",cases);
}
