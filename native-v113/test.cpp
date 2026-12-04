#include "../src/native/key_index.hpp"
#include <cassert>
#include <cstdio>
#include <random>
struct Key {unsigned code;};
constexpr Key keys[]={{5},{2},{5},{0},{5},{255},{2},{256}};
constexpr auto ix=m2key::Index<256,8>(keys,[](Key k){return k.code;});
static_assert(ix.first(5)==0 && ix.next[0]==2 && ix.next[2]==4);
static_assert(ix.next[4]==ix.end && ix.first(256)==ix.end);
int main(){
    std::mt19937 rng(113);
    for(unsigned t=0;t<10000;++t){
        bool held[8];
        for(auto& h:held)h=(rng()&1)!=0;
        for(unsigned code=0;code<=257;++code){
            bool expected=false;
            for(unsigned i=0;i<8;++i)
                if(keys[i].code==code && code<256 && held[i])expected=true;
            assert(ix.any(code,[&](unsigned i){return held[i];})==expected);
        }
    }
    std::puts("V113: 2580000 ordered key-state comparisons passed");
}
