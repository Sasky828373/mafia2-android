#include "policy.hpp"
#include <cassert>
#include <cstdio>
#include <limits>
#include <initializer_list>
int main(){
 unsigned n=0;
 for(std::size_t a=0;a<512;++a)for(std::size_t b=0;b<768;++b)for(bool mode:{false,true}){
   bool expected=a>=5&&b>=5&&(b<a||(mode&&4*b<=5*a));
   assert(m2vk::work::acceptShaderV84(a,b,mode)==expected);++n;
 }
 const auto max=std::numeric_limits<std::size_t>::max();
 assert(m2vk::work::acceptShaderV84(max,max,true));
 assert(!m2vk::work::acceptShaderV84(max,max,false));
 std::printf("V84: %u policy cases passed\n",n);
}
