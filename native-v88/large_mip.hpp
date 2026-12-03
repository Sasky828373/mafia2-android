#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>
namespace m2vk::work {
template<class Small>
class LargeMipShadow : public Small {
    static constexpr std::size_t MaxLarge=1024u*1024;
    struct Entry {
        std::uint64_t id=0;
        std::size_t size=0;
        bool active=false;
        std::array<std::uint32_t,6> valid{};
        std::unique_ptr<unsigned char[]> data;
    };
    std::array<Entry,2> large{};
    unsigned next=0;
    Entry* choose(std::uint64_t id,std::size_t n,bool initial) {
        if(!id || Small::eligible(n) || !n || n>MaxLarge)return nullptr;
        unsigned i;
        if(large[0].id==id)i=0;
        else if(large[1].id==id)i=1;
        else if(!large[0].id)i=0;
        else if(!large[1].id)i=1;
        else if(initial && large[0].active && large[1].active)return nullptr;
        else if(initial && large[0].active!=large[1].active)i=large[0].active?1u:0u;
        else i=next;
        auto& e=large[i];
        if(e.id!=id || e.size!=n){
            // Never retain an old identity after an allocation failure.
            e.id=0;e.active=false;e.valid={};
            if(e.size!=n){e.data.reset();e.size=0;}
        }
        if(!e.data){e.data.reset(new(std::nothrow) unsigned char[n]);if(!e.data)return nullptr;}
        e.active=!initial || (e.id==id && e.active);
        e.id=id;e.size=n;next=i^1u;
        return &e;
    }
    bool store(std::uint64_t id,const void* p,std::size_t n,bool initial){
        if(!p)return false;
        auto* e=choose(id,n,initial);if(!e)return false;
        std::memmove(e->data.get(),p,n);e->valid.fill(UINT32_MAX);return true;
    }
public:
    using View=typename Small::View;
    static bool eligible(std::size_t n,bool enabled){return Small::eligible(n)||(enabled && n && n<=MaxLarge);}
    View findView(std::uint64_t id,std::size_t n,bool enabled){
        if(Small::eligible(n))return Small::findView(id,n);
        if(!enabled || !id || !n || n>MaxLarge)return {};
        for(unsigned i=0;i<2;++i){auto& e=large[i];if(e.id==id && e.size==n){e.active=true;next=i^1u;return {e.data.get(),&e.valid};}}
        return {};
    }
    View acquirePartial(std::uint64_t id,std::size_t n,bool enabled){
        if(Small::eligible(n))return Small::acquirePartial(id,n);
        if(!enabled)return {};
        auto* e=choose(id,n,false);return e?View{e->data.get(),&e->valid}:View{};
    }
    void remember(std::uint64_t id,const void* p,std::size_t n,bool enabled){
        if(Small::eligible(n))Small::remember(id,p,n);else if(enabled)store(id,p,n,false);
    }
    bool rememberInitial(std::uint64_t id,const void* p,std::size_t n,bool enabled){
        if(Small::eligible(n))return Small::rememberInitial(id,p,n);
        return enabled && store(id,p,n,true);
    }
    void forget(std::uint64_t id){
        Small::forget(id);if(!id)return;
        for(auto& e:large)if(e.id==id){e.id=0;e.active=false;e.valid={};e.data.reset();e.size=0;}
    }
};
}
