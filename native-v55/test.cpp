#include "mip_rows.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
int main() {
    std::mt19937 rng(55);
    for(unsigned i=0;i<20000;++i) {
        const std::size_t pitch=4*(1+rng()%64),rows=1+rng()%64;
        std::vector<unsigned char> original(pitch*rows),next;
        for(auto& c:original)c=static_cast<unsigned char>(rng());
        next=original;
        for(unsigned j=0;j<i%16;++j)next[rng()%next.size()]^=1;
        auto band=m2vk::work::changedRows(original.data(),next.data(),pitch,rows);
        std::size_t first=rows,last=0;
        for(std::size_t y=0;y<rows;++y)
            if(std::memcmp(original.data()+y*pitch,next.data()+y*pitch,pitch)){
                if(first==rows)first=y;
                last=y+1;
            }
        assert(band.count==(first==rows?0:last-first));
        if(band.count){
            assert(band.first==first);
            std::memcpy(original.data()+band.first*pitch,next.data()+band.first*pitch,band.count*pitch);
        }
        assert(original==next);
    }
    m2vk::work::MipShadow cache;
    unsigned char data[256]{};
    cache.remember(1,data,sizeof(data));
    assert(cache.find(1,sizeof(data)));
    assert(!cache.find(1,255));
    cache.find(1,sizeof(data))[9]=77;
    assert(cache.find(1,sizeof(data))[9]==77);
    cache.remember(17,data,sizeof(data));
    assert(cache.find(1,sizeof(data))[9]==77);
    assert(cache.find(17,sizeof(data))[9]==0);
    cache.remember(9,data,sizeof(data));
    assert(!cache.find(1,sizeof(data)));
    cache.forget(1);
    assert(cache.find(17,sizeof(data)));
    cache.forget(17);
    assert(!cache.find(17,sizeof(data)));
    std::puts("V55: 20000 exact row-band checks and shadow identity/eviction checks passed");
}
