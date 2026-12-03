#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <unordered_map>
#include <vector>

namespace m2vk::work {
class NativeShaderCache {
    static constexpr uint32_t Magic=0x4331534d; // V43 format, same pinned optimizer, no-op records
    static constexpr size_t Limit=8*1024*1024, MaxWords=128*1024;
    struct Record { std::vector<uint32_t> input, output; };
    std::unordered_multimap<uint64_t,Record> records;
    std::mutex mutex;
    const char* path;
    size_t bytes=0;
    bool loaded=false, appendable=true;
    static uint64_t hash(const uint32_t* p,size_t n,uint64_t h=14695981039346656037ull) {
        for(size_t i=0;i<n;++i) h=(h^p[i])*1099511628211ull;
        return h;
    }
    static bool valid(size_t a,size_t b) {
        return a>=5 && a<=MaxWords && (b==0 || (b>=5 && b<a));
    }
    struct Header { uint32_t magic,a,b,reserved; uint64_t checksum; };
    static_assert(sizeof(Header)==24);
    void load() {
        if(loaded)return;
        loaded=true;
        FILE* f=std::fopen(path,"rb");
        if(!f)return;
        struct Close { FILE* f; ~Close(){std::fclose(f);} } close{f};
        for(;;) {
            Header h{};
            const auto got=std::fread(&h,1,sizeof(h),f);
            if(!got)break;
            if(got!=sizeof(h)||h.magic!=Magic||h.reserved||!valid(h.a,h.b)) {appendable=false;break;}
            const size_t cost=sizeof(h)+4ull*(h.a+h.b);
            if(cost>Limit-bytes){appendable=false;break;}
            Record r;
            r.input.resize(h.a);r.output.resize(h.b);
            if(std::fread(r.input.data(),4,h.a,f)!=h.a||std::fread(r.output.data(),4,h.b,f)!=h.b||
               r.input[0]!=0x07230203u||(!r.output.empty()&&r.output[0]!=0x07230203u)||
               hash(r.output.data(),h.b,hash(r.input.data(),h.a))!=h.checksum) {appendable=false;break;}
            records.emplace(hash(r.input.data(),h.a),std::move(r));
            bytes+=cost;
        }
    }
public:
    explicit NativeShaderCache(const char* filename):path(filename){}
    bool find(const uint32_t* input,size_t n,std::vector<uint32_t>& out) {
        if(!input||n<5||n>MaxWords)return false;
        std::lock_guard<std::mutex> lock(mutex);
        load();
        const auto range=records.equal_range(hash(input,n));
        for(auto it=range.first;it!=range.second;++it) {
            const auto& r=it->second;
            if(r.input.size()==n && std::memcmp(r.input.data(),input,4*n)==0) {
                out=r.output.empty()?r.input:r.output;return true;
            }
        }
        return false;
    }
    void put(const uint32_t* input,size_t n,const std::vector<uint32_t>& out) {
        if(!input||!valid(n,out.size())||input[0]!=0x07230203u||(!out.empty()&&out[0]!=0x07230203u))return;
        std::lock_guard<std::mutex> lock(mutex);
        load();
        const auto key=hash(input,n);
        const auto range=records.equal_range(key);
        for(auto it=range.first;it!=range.second;++it)
            if(it->second.input.size()==n&&!std::memcmp(it->second.input.data(),input,4*n))return;
        const size_t cost=sizeof(Header)+4*(n+out.size());
        if(!appendable||cost>Limit-bytes)return;
        // An incomplete tail is detected on next load. Never use a partial record.
        FILE* f=std::fopen(path,"ab");
        if(!f)return;
        const Header h{Magic,static_cast<uint32_t>(n),static_cast<uint32_t>(out.size()),0,
                       hash(out.data(),out.size(),key)};
        const bool ok=std::fwrite(&h,1,sizeof(h),f)==sizeof(h)&&
            std::fwrite(input,4,n,f)==n&&std::fwrite(out.data(),4,out.size(),f)==out.size();
        const int closed=std::fclose(f);
        if(!ok||closed){appendable=false;return;}
        bytes+=cost;
        records.emplace(key,Record{{input,input+n},out});
    }
};
}
