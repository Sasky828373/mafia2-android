#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace m2vk::work {
struct ChangedRows { std::size_t first=0, count=0; };
inline ChangedRows changedRows(const unsigned char* old,const unsigned char* next,
                              std::size_t pitch,std::size_t rows) {
    std::size_t first=0;
    while(first<rows && !std::memcmp(old+first*pitch,next+first*pitch,pitch))++first;
    if(first==rows)return {};
    std::size_t end=rows;
    while(end>first+1 && !std::memcmp(old+(end-1)*pitch,next+(end-1)*pitch,pitch))--end;
    return {first,end-first};
}
class MipShadow {
    static constexpr std::size_t Max=64*1024, Buckets=8;
    using Masks=std::array<std::uint32_t,6>;
    struct Entry {
        std::uint64_t id=0;
        std::size_t bytes=0;
        bool active=false;
        Masks valid{};
        std::array<unsigned char,Max> data;
    };
    struct Bucket { std::array<Entry,2> ways{}; unsigned next=0; };
    std::array<Bucket,Buckets> buckets{};
    Entry* choose(std::uint64_t id,std::size_t n,bool initial) {
        if(!id||!eligible(n))return nullptr;
        auto& b=buckets[id%Buckets];
        unsigned i;
        if(b.ways[0].id==id)i=0;
        else if(b.ways[1].id==id)i=1;
        else if(!b.ways[0].id)i=0;
        else if(!b.ways[1].id)i=1;
        else if(initial && b.ways[0].active && b.ways[1].active)return nullptr;
        else if(initial && b.ways[0].active!=b.ways[1].active)i=b.ways[0].active?1u:0u;
        else i=b.next;
        auto& e=b.ways[i];
        const bool active=!initial || (e.id==id && e.active);
        if(e.id!=id || e.bytes!=n)e.valid={};
        e.bytes=n;e.id=id;e.active=active;b.next=i^1u;
        return &e;
    }
    bool store(std::uint64_t id,const void* p,std::size_t n,bool initial) {
        if(!p)return false;
        auto* e=choose(id,n,initial);
        if(!e)return false;
        std::memmove(e->data.data(),p,n);
        e->valid.fill(UINT32_MAX);
        return true;
    }
public:
    struct View {
        unsigned char* data=nullptr;
        Masks* valid=nullptr;
        bool known(unsigned face,unsigned mip) const {
            return valid && face<6 && mip<32 && ((*valid)[face] & (std::uint32_t(1)<<mip));
        }
        void mark(unsigned face,unsigned mip) const {
            if(valid && face<6 && mip<32)(*valid)[face]|=std::uint32_t(1)<<mip;
        }
    };
    static bool eligible(std::size_t n){return n && n<=Max;}
    View findView(std::uint64_t id,std::size_t n) {
        if(!id||!eligible(n))return {};
        auto& b=buckets[id%Buckets];
        for(unsigned i=0;i<2;++i) {
            auto& e=b.ways[i];
            if(e.id==id && e.bytes==n) {
                e.active=true;b.next=i^1u;
                return {e.data.data(),&e.valid};
            }
        }
        return {};
    }
    unsigned char* find(std::uint64_t id,std::size_t n) {
        auto v=findView(id,n);
        if(!v.valid)return nullptr;
        for(auto mask:*v.valid)if(mask!=UINT32_MAX)return nullptr;
        return v.data;
    }
    View acquirePartial(std::uint64_t id,std::size_t n) {
        auto* e=choose(id,n,false);
        return e?View{e->data.data(),&e->valid}:View{};
    }
    void remember(std::uint64_t id,const void* p,std::size_t n){store(id,p,n,false);}
    bool rememberInitial(std::uint64_t id,const void* p,std::size_t n){return store(id,p,n,true);}
    void forget(std::uint64_t id) {
        if(!id)return;
        for(auto& e:buckets[id%Buckets].ways)
            if(e.id==id){e.id=0;e.active=false;e.valid={};}
    }
};
}
