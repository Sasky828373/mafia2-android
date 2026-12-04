#include "geometry.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
using namespace m2vk::work;
int main(){
 std::mt19937 rng(83); unsigned cases=0;
 auto leaf=[](const auto* a,const auto* b,std::size_t p,std::size_t e,auto emit){
     for(;p<e;){auto n=std::min<std::size_t>(256,e-p);if(std::memcmp(a+p,b+p,n))emit(p,p+n);p+=n;}
 };
 for(unsigned i=0;i<4096;++i){
   const std::size_t n=1+rng()%131072,first=rng()%n,end=first+rng()%(n-first+1);
   std::vector<std::uint8_t> a(n,17),b=a,out=a;
   for(unsigned j=0;j<i%41 && first<end;++j)b[first+rng()%(end-first)]^=std::uint8_t(1+rng()%255);
   std::size_t prev=first;
   hierarchicalGeometry(a.data(),b.data(),first,end,leaf,[&](auto x,auto y){assert(x>=prev&&y<=end&&x<y);std::copy(b.begin()+x,b.begin()+y,out.begin()+x);prev=y;});
   assert(out==b);++cases;
 }
 assert(!coarseSparseScan(65535,false));
 assert(coarseSparseScan(65536,false));
 assert(coarseSparseScan(1024*1024,false));
 assert(!coarseSparseScan(1024*1024+1,false));
 assert(coarseSparseScan(4*1024*1024,true));
 {
   std::vector<std::uint8_t> a(1024*1024,17),b=a,out=a;
   b[17]=5;b[1000000]=9;
   unsigned leafCalls=0;std::size_t upload=0;
   hierarchicalGeometry(a.data(),b.data(),0,a.size(),
       [&](auto* x,auto* y,auto p,auto e,auto emit){++leafCalls;leaf(x,y,p,e,emit);},
       [&](auto x,auto y){upload+=y-x;std::copy(b.begin()+x,b.begin()+y,out.begin()+x);});
   assert(out==b && leafCalls==2 && upload==512);
   std::fill(b.begin(),b.end(),99);
   leafCalls=0;
   hierarchicalGeometry(a.data(),b.data(),0,a.size(),
       [&](auto* x,auto* y,auto p,auto e,auto emit){++leafCalls;leaf(x,y,p,e,emit);},
       [&](auto x,auto y){std::copy(b.begin()+x,b.begin()+y,out.begin()+x);});
   assert(out==b && leafCalls==64);
   std::puts("V142: exact 1 MiB sparse and dense geometry checks");
 }
 std::vector<std::uint8_t> a(4*1024*1024,0),b=a,out=a;
 assert(largeSparseCandidate(a.data(),b.data(),0,a.size()));
 b[12345]=7;b[3*1024*1024+15]=9;
 unsigned leaves=0;std::size_t uploaded=0;
 hierarchicalGeometry(a.data(),b.data(),0,a.size(),[&](auto* x,auto* y,auto p,auto e,auto emit){++leaves;leaf(x,y,p,e,emit);},[&](auto x,auto y){uploaded+=y-x;std::copy(b.begin()+x,b.begin()+y,out.begin()+x);});
 assert(out==b&&leaves==2&&uploaded==512);
 std::fill(b.begin(),b.end(),1);assert(!largeSparseCandidate(a.data(),b.data(),0,a.size()));
 std::printf("V83: %u exact geometry cases; synthetic 4 MiB buffer: %u dirty chunks, %zu bytes emitted\n",cases,leaves,uploaded);
}
