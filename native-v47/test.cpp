#include "hot_uniform.hpp"
#include <cassert>
#include <cstdio>
#include <map>
#include <random>

int main() {
    using Cache=m2vk::work::HotUniformSets<std::uint64_t>;
    using Key=Cache::Key;
    Cache cache;
    std::map<Key,std::uint64_t> reference;
    std::mt19937 rng(4703);
    std::uint64_t next=1,hits=0,misses=0;
    for(unsigned i=0;i<500000;++i) {
        const unsigned action=rng()%64;
        if(action==0) {
            const std::uint32_t page=rng()%8;
            cache.forgetPage(page);
            for(auto it=reference.begin();it!=reference.end();) {
                if(it->first[0]==page||it->first[2]==page)it=reference.erase(it);
                else ++it;
            }
        } else if(action==1) {
            cache.clear();reference.clear();
        } else {
            const Key key{std::uint32_t(rng()%8u),std::uint32_t(16u*(1u+rng()%8u)),std::uint32_t(rng()%8u),std::uint32_t(16u*(1u+rng()%8u))};
            auto found=reference.find(key);
            const auto v=cache.find(key);
            if(v) {
                assert(found!=reference.end()&&found->second==v);
                ++hits;
            } else {
                ++misses;
                if(found==reference.end())found=reference.emplace(key,next++).first;
                cache.remember(key,found->second);
                assert(cache.find(key)==found->second);
            }
        }
        // Every cached result must be current, including after index reuse.
        if(i%113==0) {
            for(const auto& item:reference) {
                const auto v=cache.find(item.first);
                assert(!v||v==item.second);
            }
        }
    }
    // Force adversarial collisions and same-key handle replacement.
    m2vk::work::HotUniformSets<std::uint64_t,1> single;
    const Key a{1,32,2,64},b{2,32,3,64};
    single.remember(a,1);assert(single.find(a)==1);
    single.remember(b,2);assert(!single.find(a)&&single.find(b)==2);
    single.forgetPage(1);assert(single.find(b)==2);
    single.forgetPage(3);assert(!single.find(b));
    single.remember(b,3);assert(single.find(b)==3);
    single.clear();assert(!single.find(b));
    // Exercise pointer-style Vulkan handle types as well.
    int v=0;
    m2vk::work::HotUniformSets<int*> pointerCache;
    pointerCache.remember(a,&v);assert(pointerCache.find(a)==&v);
    pointerCache.forgetPage(2);assert(!pointerCache.find(a));
    assert(hits&&misses);
    std::printf("V47: 500000 exact descriptor cache/lifetime operations, hits=%llu misses=%llu\n",
                static_cast<unsigned long long>(hits),static_cast<unsigned long long>(misses));
}
