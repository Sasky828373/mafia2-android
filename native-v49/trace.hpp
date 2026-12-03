#pragma once
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <cstdarg>
namespace m2vk::work {
class GraphicsTrace {
    std::FILE* file=nullptr;
    unsigned frames=0, rows=0;
    bool consumed=false;
public:
    GraphicsTrace()=default;
    GraphicsTrace(const GraphicsTrace&)=delete;
    GraphicsTrace& operator=(const GraphicsTrace&)=delete;
    ~GraphicsTrace(){if(file)std::fclose(file);}
    explicit operator bool() const {return file!=nullptr;}
    void begin(bool enabled, unsigned long long frame) {
        if(!enabled)return;
        if(!file && !consumed) {
            if(auto* marker=std::fopen("mafia2-gfx-capture.now","rb")) {
                std::fclose(marker);
                file=std::fopen("mafia2-graphics-trace.csv","wb");
                consumed=true;
                if(file) {
                    std::remove("mafia2-gfx-capture.now");
                    std::fputs("# v49 event,frame,fields (attempted draws; not a replay capture)\n",file);
                }
            }
        }
        if(file)line("frame_begin,%llu",frame);
    }
    void line(const char* fmt,...) {
        if(!file||rows>=100000)return;
        ++rows;
        va_list args;va_start(args,fmt);std::vfprintf(file,fmt,args);va_end(args);
        std::fputc('\n',file);
    }
    void end(unsigned long long frame) {
        if(!file)return;
        line("frame_end,%llu",frame);
        std::fflush(file);
        if(++frames>=30||rows>=100000) {
            std::fprintf(file,"# capture_end frames=%u rows=%u\n",frames,rows);
            std::fclose(file);file=nullptr;
        }
    }
    // Fingerprint a bounded prefix and suffix (not a full content proof).
    // Only called on capture and never reads GPU or unbounded memory.
    static std::uint64_t sample(const void* ptr,std::size_t n) {
        if(!ptr)return 0;
        const auto* p=static_cast<const unsigned char*>(ptr);
        std::uint64_t h=14695981039346656037ull;
        const auto first=n<4096?n:4096;
        for(std::size_t i=0;i<first;++i)h=(h^p[i])*1099511628211ull;
        if(n>4096) {
            const auto start=n>8192?n-4096:4096;
            for(std::size_t i=start;i<n;++i)h=(h^p[i])*1099511628211ull;
        }
        return h;
    }
};
}
