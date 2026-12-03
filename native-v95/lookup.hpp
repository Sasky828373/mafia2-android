#pragma once
#include <cstddef>
#include <cstdint>
namespace m2v95 {
template<class Chunk> struct StableChunkCache {
    const void* owner=nullptr;
    std::uint32_t index=0;
    Chunk* pointer=nullptr;
    template<class Load> Chunk* get(const void* table,std::uint32_t i,Load load) noexcept {
        if(owner==table && index==i && pointer)return pointer;
        auto* p=load(i);
        if(p){owner=table;index=i;pointer=p;}
        return p;
    }
};
template<class Key,class Binding> struct PipelinePair {
    Key firstKey{}, secondKey{};
    Binding first{}, second{};
    const Binding* find(const Key& key) {
        if(first.handle && firstKey==key)return &first;
        if(second.handle && secondKey==key){
            auto k=firstKey;firstKey=secondKey;secondKey=k;
            auto v=first;first=second;second=v;
            return &first;
        }
        return nullptr;
    }
    void remember(const Key& key,const Binding& value) {
        secondKey=firstKey;second=first;firstKey=key;first=value;
    }
};
}
