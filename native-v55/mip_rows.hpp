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
// Stores exact uploaded bytes, not hashes. Only the render thread uses this.
class MipShadow {
    static constexpr std::size_t Max=64*1024, Slots=16;
    struct Entry {
        std::uint64_t id=0;
        std::size_t bytes=0;
        std::array<unsigned char,Max> data;
    };
    std::array<Entry,Slots> entries{};
public:
    unsigned char* find(std::uint64_t id,std::size_t n) {
        auto& e=entries[id%Slots];
        return id && e.id==id && e.bytes==n ? e.data.data():nullptr;
    }
    void remember(std::uint64_t id,const void* p,std::size_t n) {
        if(!id||!p||!n||n>Max)return;
        auto& e=entries[id%Slots];
        std::memcpy(e.data.data(),p,n);
        e.bytes=n;e.id=id;
    }
    void forget(std::uint64_t id) {
        auto& e=entries[id%Slots];
        if(e.id==id)e.id=0;
    }
};
}
