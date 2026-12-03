#include "hot.hpp"
#include <map>
#include <random>
#include <cassert>
#include <cstdio>
using Key=std::array<uint32_t,35>;
using Cache=m2vk::work::HotMaterialSets<Key,uint64_t>;
static Key key(unsigned i) { Key k{}; k[0]=3;k[1]=1;k[2]=7;k[3]=9;k[4]=i+1;k[5]=11;k.back()=i%4;return k; }
int main(){
 Cache c;std::map<Key,uint64_t> m; std::mt19937 rng(66);unsigned hits=0,oldhits=0;
 for(unsigned i=0;i<10000;++i){auto k=key(i%16);auto& b=c.bucket(k);auto* p=b.find(k);if(p){assert(p==&m.at(k));++hits;}else{auto it=m.emplace(k,i).first;b.rememberMissing(k,&it->second);}if(i&&key((i-1)%16)==k)++oldhits;}
 assert(hits>oldhits);printf("Synthetic same-first-texture sequence: %u / 10000 hits; old index: %u\n",hits,oldhits);
 for(unsigned i=0;i<500000;++i){auto k=key(rng()%1024);if(i%7==0){c.forget(k);m.erase(k);assert(!c.bucket(k).find(k));}else{auto& b=c.bucket(k);auto* p=b.find(k);if(p){assert(m.count(k)&&p==&m.at(k));}else{auto it=m.emplace(k,i).first;b.rememberMissing(k,&it->second);assert(b.find(k)==&it->second);}}}
 puts("V66: 500000 lookup, collision and invalidation cases passed");
}
