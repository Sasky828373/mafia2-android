#include "host_lookup.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    constexpr unsigned bits=4,mask=15;
    std::array<std::array<std::atomic<void*>,16>,4> chunks{};
    std::array<int,64> objects{};
    std::array<bool,4> present{true,true,false,true};
    unsigned lookups=0;
    auto find=[&](unsigned i)->std::atomic<void*>*{
        ++lookups;
        assert(i<chunks.size());
        return present[i]?chunks[i].data():nullptr;
    };
    std::mt19937 rng(122);
    for(unsigned i=0;i<64;++i)chunks[i>>bits][i&mask].store(&objects[i]);
    for(unsigned n=0;n<200000;++n){
        unsigned index=rng()%100,published=rng()%65;
        unsigned changed=rng()%64;
        void* next=(rng()&1)?static_cast<void*>(&objects[changed]):nullptr;
        chunks[changed>>bits][changed&mask].store(next,std::memory_order_release);
        void* got=reinterpret_cast<void*>(1);
        unsigned before=lookups;
        bool valid=m2v122::checkedLookup(index,published,bits,mask,find,got);
        bool expected=index<published&&present[index>>bits];
        assert(valid==expected);
        assert(got==(expected?chunks[index>>bits][index&mask].load():nullptr));
        assert(lookups-before==unsigned(index<published));
    }
    // A valid but released slot is distinct from an invalid index.
    chunks[0][0].store(nullptr);
    void* got=&objects[0];
    assert(m2v122::checkedLookup(0,1,bits,mask,find,got)&&!got);
    assert(!m2v122::checkedLookup(1,1,bits,mask,find,got)&&!got);
    std::puts("V122: 200000 valid, dead, missing and out-of-range slot checks passed");
}
