#include "reference.hpp"
#include "optimized.hpp"
#include <random>
#include <limits>
#include <cstdio>
#include <array>
#include <utility>
static std::mt19937 rng(61);
static uint32_t allocate(unsigned n) {
    const auto a=static_cast<uint32_t>(memory.size());
    memory.resize(a+n,0);
    return a;
}
static void box(uint32_t addr,bool hit) {
    for(unsigned i=0;i<3;++i) {
        float a=hit?-1.f:3.f, b=hit?2.f:4.f;
        if(rng()%13==0)a=std::numeric_limits<float>::quiet_NaN();
        if(rng()%13==0)b=std::numeric_limits<float>::quiet_NaN();
        put(addr+4*i,a);put(addr+12+4*i,b);
    }
}
struct Scene {
    uint32_t tree=0,q=0,root=0;
    unsigned depth;
    std::vector<uint32_t> tables,buckets;
    explicit Scene(unsigned d,bool comb=false):depth(d) {
        memory.assign(128,0); // address 0 remains readable in the mock
        tree=allocate(0x50);q=allocate(28);
        for(unsigned i=0;i<3;++i){put(q+i*4,0.f);put(q+16+i*4,1.f);}
        const auto levels=allocate(4*d);
        put(tree+0x44,levels);
        for(unsigned i=0;i<d;++i) {
            tables.push_back(allocate(0x28));buckets.push_back(allocate(8*4));
            put(levels+i*4,tables.back());
            put(tables.back()+0x18,buckets.back());put(tables.back()+0x24,7u);
        }
        root=node(d,1,2,3,true,comb);
    }
    uint32_t node(unsigned l,uint32_t x,uint32_t y,uint32_t z,bool descend,bool comb) {
        const auto a=allocate(0x34);
        put(a,x);put(a+4,y);put(a+8,z);
        box(a+0xc,comb||rng()%4!=0);
        const unsigned objects=comb?1:rng()%4;
        uint32_t first=0;
        for(unsigned j=0;j<objects;++j){
            const auto o=allocate(0x1c);box(o,comb||rng()%3!=0);
            put(o+0x18,first);first=o;
        }
        put(a+0x24,first);
        if(l<depth){
            const auto hash=(x*0x466f45du+y*0x127409fu+z*0x4f9ffb7u)&7u;
            const auto p=buckets[l]+4*hash;
            put(a+0x28,R32(p));put(p,a);
        }
        const unsigned mask=l&&descend?(comb?255u:(rng()%3==0?0u:rng()&255u)):0;
        put(a+0x30,uint16_t(mask));
        for(unsigned b=0;b<8;++b)
            if(mask&(1u<<b))
                node(l-1,2*x+(b&1),2*y+((b>>1)&1),2*z+(b>>2),!comb||b==7,comb);
        return a;
    }
};
int main(){
    std::uint64_t originalReads=0,newReads=0;
    for(unsigned i=0;i<2001;++i){
        Scene scene(i==2000?24:1+rng()%4,i==2000);
        std::vector<uint32_t> a,b;
        const unsigned stop=i%5?0:1+rng()%9;
        reads=0;
        const auto ar=m2oct_reference::Walk(scene.tree,uint8_t(scene.depth),scene.root,scene.q,
            [&](uint32_t o){a.push_back(o);return !stop||a.size()<stop;});
        const auto before=reads;
        reads=0;
        const auto br=m2oct::Walk(scene.tree,uint8_t(scene.depth),scene.root,scene.q,
            [&](uint32_t o){b.push_back(o);return !stop||b.size()<stop;});
        assert(a==b&&ar==br);
        assert(reads<=before);
        originalReads+=before;newReads+=reads;
    }
    assert(newReads<originalReads);
    std::printf("V61: 2001 actual before/after octree traversals matched, guest read calls %llu -> %llu (synthetic scenes only)\n",
        static_cast<unsigned long long>(originalReads),static_cast<unsigned long long>(newReads));
}
