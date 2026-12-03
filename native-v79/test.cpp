#include "v67_scan.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
using namespace m2vk::work;
int main(){
 std::mt19937 rng(79);
 for(unsigned i=0;i<100000;++i){
  const std::size_t bytes=1+rng()%129,n=1+rng()%129,off=i%17;
  const std::size_t begin=rng()%(n+1),end=begin+rng()%(n-begin+1);
  std::vector<unsigned char> a(off+n*bytes+16),b;
  for(auto& c:a)c=static_cast<unsigned char>(rng());
  b=a;
  for(unsigned j=0;j<i%13;++j)b[off+rng()%(n*bytes)]^=1;
  if(i%11==0 && begin<end)b[off+end*bytes-1]^=1;
  if(i%17==0)b=a;
  std::size_t expect=begin;
  for(auto j=begin;j<end;++j)if(std::memcmp(a.data()+off+j*bytes,b.data()+off+j*bytes,bytes))expect=j+1;
  assert(lastChangedUnit(a.data()+off,b.data()+off,begin,end,bytes)==expect);
 }
 assert(lastChangedUnit(nullptr,nullptr,0,0,4)==0);
 std::puts("V79: 100000 exact suffix searches passed");
}
