#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2vk::work {
struct ChangedRows {
    std::size_t first=0, count=0;
};
inline ChangedRows changedRows(const unsigned char* old,const unsigned char* next,
                              std::size_t pitch,std::size_t rows) {
    std::size_t first=0;
    while(first<rows && !std::memcmp(old+first*pitch,next+first*pitch,pitch))++first;
    if(first==rows)return {};
    std::size_t end=rows;
    while(end>first+1 && !std::memcmp(old+(end-1)*pitch,next+(end-1)*pitch,pitch))--end;
    return {first,end-first};
}
// Exact uploaded bytes. Two ways per bucket, render-thread only.
class MipShadow {
    static constexpr std::size_t Max=64*1024, Buckets=8;
    struct Entry {
        std::uint64_t id=0;
        std::size_t bytes=0;
        std::array<unsigned char,Max> data;
    };
    struct Bucket {
        std::array<Entry,2> ways{};
        unsigned next=0;
    };
    std::array<Bucket,Buckets> buckets{};
public:
    unsigned char* find(std::uint64_t id,std::size_t n) {
        if(!id||!n||n>Max)return nullptr;
        auto& b=buckets[id%Buckets];
        for(unsigned i=0;i<2;++i) {
            auto& e=b.ways[i];
            if(e.id==id && e.bytes==n) {
                b.next=i^1u;
                return e.data.data();
            }
        }
        return nullptr;
    }
    void remember(std::uint64_t id,const void* p,std::size_t n) {
        if(!id||!p||!n||n>Max)return;
        auto& b=buckets[id%Buckets];
        const unsigned i=b.ways[0].id==id?0u:b.ways[1].id==id?1u:
            !b.ways[0].id?0u:!b.ways[1].id?1u:b.next;
        auto& e=b.ways[i];
        std::memmove(e.data.data(),p,n);
        e.bytes=n;e.id=id;
        b.next=i^1u;
    }
    void forget(std::uint64_t id) {
        if(!id)return;
        for(auto& e:buckets[id%Buckets].ways)
            if(e.id==id)e.id=0;
    }
};
}
