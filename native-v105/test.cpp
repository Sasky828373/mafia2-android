#include "query.hpp"
#include "../native-v66/hot.hpp"
#include "../native-v47/hot_uniform.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <unordered_map>
#include <map>
using Q=m2vk::work::QueryStateHotV105<unsigned>;
using Key=std::array<uint32_t,35>;
static Key material(unsigned i) {
    Key k{};k[0]=3;k[1]=1;k[2]=7;k[3]=9;k[4]=i+1;k[5]=11;k.back()=i%4;return k;
}
int main(){
    std::mt19937 rng(105);
    Q q;
    std::unordered_map<uint32_t,unsigned> states;
    uint64_t epoch=0;
    for(unsigned i=0;i<100000;++i){
        uint32_t guest=(rng()%256)*16u+16;
        if(i%7==0){if(states.erase(guest))++epoch;}
        else {
            auto& v=q.get(states,epoch,guest);
            assert(&v==&states.at(guest));v=i;
            assert(q.get(states,epoch,guest)==i);
        }
    }
    m2vk::work::HotMaterialSets<Key,unsigned,64> old;
    m2vk::work::HotMaterialSets<Key,unsigned,256> larger;
    std::map<Key,unsigned> backing;
    unsigned oldHits=0,newHits=0;
    for(unsigned i=0;i<100000;++i){
        auto key=material(i%300);
        auto it=backing.emplace(key,i).first;
        auto& a=old.bucket(key);auto& b=larger.bucket(key);
        if(auto* v=a.find(key)){assert(v==&it->second);++oldHits;}else a.rememberMissing(key,&it->second);
        if(auto* v=b.find(key)){assert(v==&it->second);++newHits;}else b.rememberMissing(key,&it->second);
        if(i%97==0){old.forget(key);larger.forget(key);backing.erase(key);assert(!b.find(key)&&!a.find(key));}
    }
    m2vk::work::HotUniformSets<uint64_t,256> u;
    using UK=decltype(u)::Key;
    std::map<UK,uint64_t> refs;
    for(unsigned i=0;i<100000;++i){
        UK key{uint32_t(rng()%16),uint32_t(rng()%16)*16,uint32_t(rng()%16),uint32_t(rng()%16)*16};
        if(i%31==0){
            u.forgetPage(key[0]);
            for(auto it=refs.begin();it!=refs.end();){
                if(it->first[0]==key[0]||it->first[2]==key[0])it=refs.erase(it);else ++it;
            }
        }else{
            auto it=refs.emplace(key,uint64_t(i)+1).first;
            auto hit=u.find(key);assert(!hit||hit==it->second);
            u.remember(key,it->second);assert(u.find(key)==it->second);
        }
    }
    std::printf("V105: 300000 query/material/uniform operations; synthetic material hits %u -> %u\n",oldHits,newHits);
}
