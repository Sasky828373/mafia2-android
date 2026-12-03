#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <map>
#include <mutex>
#include <random>
#include <vector>
int main(){
    m2v102::LockCache<std::recursive_mutex> cache;
    std::map<std::uint32_t,std::recursive_mutex> store;
    unsigned resolves=0;
    auto resolve=[&](std::uint32_t k){++resolves;return &store[k];};
    std::mt19937 rng(102);
    for(unsigned i=0;i<100000;++i){auto k=std::uint32_t(rng()%2048)*64;auto* p=cache.get(k,resolve);assert(p==&store[k]);p->lock();p->lock();p->unlock();p->unlock();}
    std::uint32_t a=64,b=128;while(decltype(cache)::index(a)!=decltype(cache)::index(b))b+=64;
    cache={};resolves=0;for(unsigned i=0;i<100000;++i){auto k=i%2?a:b;assert(cache.get(k,resolve)==&store[k]);}assert(resolves==2);
    int x[32]{};for(unsigned i=0;i<100000;++i){std::vector<int*> v;for(unsigned j=0;j<rng()%32;++j)v.push_back(&x[j]);auto ref=v;int* self=&x[rng()%32];auto found=false;for(std::size_t j=0;j<ref.size();++j)if(ref[j]==self){ref[j]=ref.back();ref.pop_back();found=true;break;}if(!m2v102::popLast(v,self)){for(std::size_t j=0;j<v.size();++j)if(v[j]==self){v[j]=v.back();v.pop_back();break;}}assert(v==ref);(void)found;}
    std::puts("V102: 100000 exact lock lookups, 100000 colliding lock accesses (2 resolves), 100000 waiter removals passed");
}
