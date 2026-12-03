#pragma once
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <memory>
#include <new>
#include <utility>
namespace m2v87 {
class Snapshot {
    static constexpr std::size_t Budget=8u*1024*1024;
    static inline std::atomic<std::size_t> live{0};
    std::unique_ptr<unsigned char[]> bytes;
    std::size_t length=0;
public:
    Snapshot()=default;
    Snapshot(const Snapshot& other){capture(other.bytes.get(),other.length,true);}
    Snapshot& operator=(const Snapshot& other){
        if(this!=&other)capture(other.bytes.get(),other.length,true);
        return *this;
    }
    Snapshot(Snapshot&& other) noexcept:bytes(std::move(other.bytes)),length(std::exchange(other.length,0)){}
    Snapshot& operator=(Snapshot&& other) noexcept {
        if(this!=&other){clear();bytes=std::move(other.bytes);length=std::exchange(other.length,0);}
        return *this;
    }
    ~Snapshot(){clear();}
    static constexpr std::size_t limit(bool large){return large?2u*1024*1024:64u*1024;}
    static std::size_t liveBytes(){return live.load(std::memory_order_relaxed);}
    void clear(){
        bytes.reset();
        if(length){live.fetch_sub(length,std::memory_order_relaxed);length=0;}
    }
    bool capture(const unsigned char* src,std::size_t n,bool large){
        clear();
        if(!src || !n || n>limit(large))return false;
        auto used=live.load(std::memory_order_relaxed);
        do {if(used>Budget || n>Budget-used)return false;}
        while(!live.compare_exchange_weak(used,used+n,std::memory_order_relaxed));
        bytes.reset(new(std::nothrow) unsigned char[n]);
        if(!bytes){live.fetch_sub(n,std::memory_order_relaxed);return false;}
        length=n;std::memcpy(bytes.get(),src,n);return true;
    }
    bool matches(const unsigned char* src,std::size_t n) const {
        return src && length && n==length && std::memcmp(bytes.get(),src,n)==0;
    }
};
}
