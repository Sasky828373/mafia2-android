#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace m2vk::work {
template<class Key,class Value,std::size_t Buckets=64>
class HotMaterialSets {
    static_assert(Buckets && !(Buckets&(Buckets-1)));
public:
    struct Entry { Key key{}; Value* value=nullptr; };
    struct Bucket {
        std::array<Entry,2> entries{};
        unsigned next=0;
        Value* find(const Key& key) {
            for(unsigned i=0;i<2;++i)if(entries[i].value && entries[i].key==key){next=i^1u;return entries[i].value;}
            return nullptr;
        }
        // Call only after a failed find on this bucket, with no intervening
        // mutation. Avoid the redundant full-key lookup on map fallback.
        void rememberMissing(const Key& key,Value* value) {
            const unsigned i=!entries[0].value?0u:!entries[1].value?1u:next;
            entries[i]={key,value};next=i^1u;
        }
        void remember(const Key& key,Value* value) {
            if(!find(key))rememberMissing(key,value);
        }
        void forget(const Key& key) {
            for(auto& e:entries)if(e.value&&e.key==key)e.value=nullptr;
        }
    };
private:
    std::array<Bucket,Buckets> buckets{};
public:
    Bucket& bucket(const Key& key) {
        auto h=std::uint64_t(key[0])*0x9e3779b185ebca87ull+key[1];
        const auto mask=static_cast<unsigned>(key[0])&0xffffu;
        if(mask){
            const unsigned first=__builtin_ctz(mask),last=31u-__builtin_clz(mask);
            h^=std::uint64_t(key[2+2*first])*0xc2b2ae3d27d4eb4full;
            h^=std::uint64_t(key[3+2*first])*0x165667b19e3779f9ull;
            if(last!=first){
                h^=std::uint64_t(key[2+2*last])*0x94d049bb133111ebull;
                h^=std::uint64_t(key[3+2*last])*0xbf58476d1ce4e5b9ull;
            }
        }
        h^=std::uint64_t(key.back())*0xd6e8feb86659fd93ull;
        h^=h>>32;h^=h>>17;
        return buckets[h&(Buckets-1)];
    }
    void forget(const Key& key){bucket(key).forget(key);}
};
}
