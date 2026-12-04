#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <unordered_map>
int main(){
 std::mt19937 rng(107);
 for(unsigned t=0;t<100000;++t){
  const std::size_t n=1+rng()%255,off=t%17;
  std::vector<std::uint8_t> a(n+off+16),b,g;
  for(auto& x:a)x=static_cast<std::uint8_t>(rng());
  b=a;g=a;
  if(t%5)for(unsigned j=0;j<t%32+1;++j)b[off+rng()%n]^=1;
  std::size_t expected=0;
  for(std::size_t i=0;i<n;i+=16){auto len=std::min(n-i,std::size_t(16));if(std::memcmp(a.data()+off+i,b.data()+off+i,len))expected+=len;}
  auto w=m2v107::uploadSmall(g.data()+off,t%2?a.data()+off:g.data()+off,b.data()+off,n);
  assert(w==expected&&g==b);if(t%2)assert(a==b);
 }
 std::unordered_multimap<std::uint64_t,std::vector<std::uint32_t>> map;
 for(unsigned i=0;i<20000;++i){
  std::vector<std::uint32_t> v(i%513);for(auto& x:v)x=rng();
  auto h=m2v107::shaderHash(v.data(),v.size());auto copy=v;
  assert(h==m2v107::shaderHash(copy.data(),copy.size()));
  map.emplace(h,v);auto range=map.equal_range(h);bool found=false;
  for(auto it=range.first;it!=range.second;++it)if(it->second==copy)found=true;
  assert(found);
 }
 std::vector<std::uint8_t> a(128),b=a;b[32]=1;
 auto w=m2v107::uploadSmall(a.data(),a.data(),b.data(),a.size());assert(w==16&&a==b);
 std::printf("V107: 100000 exact small uniform cases, 20000 shader lookup cases; 128 -> %zu bytes\n",w);
}
