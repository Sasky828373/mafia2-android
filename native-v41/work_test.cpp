#include "v35_inflate.hpp"
#include "shader_cache.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <cstring>
#include <zlib.h>
int main() {
    using namespace m2inflate35;
    std::mt19937 rng(4103);
    std::vector<uint8_t> window(32768),expected(32768+512),out(512);
    for(unsigned i=0;i<30000;++i) {
        const unsigned size=1u<<(8+rng()%8);
        const unsigned have=1+rng()%size,write=rng()%size;
        const unsigned hist=rng()%128, distance=1+rng()%std::min(32768u,have+hist);
        const unsigned length=3+rng()%256;
        for(unsigned j=0;j<size;++j)window[j]=uint8_t(j*47+i);
        for(unsigned j=0;j<have;++j)expected[j]=window[(write+size-have+j)%size];
        for(unsigned j=0;j<hist;++j)expected[have+j]=out[j]=uint8_t(j*13+i);
        for(unsigned j=0;j<length;++j)expected[have+hist+j]=expected[have+hist+j-distance];
        assert(copyWindowMatch(out.data()+hist,distance,length,hist,{window.data(),size,have,write}));
        assert(!std::memcmp(out.data()+hist,expected.data()+have+hist,length));
        // A missing history must not modify output.
        if(have+hist<32768) {
            auto old=out;
            assert(!copyWindowMatch(out.data()+hist,have+hist+1,length,hist,{window.data(),size,have,write}));
            assert(old==out);
        }
    }
    const char* path="v41-test-shaders.bin";
    std::remove(path);
    const std::vector<uint32_t> source={0x07230203,1,2,3,4,5,6,7};
    const std::vector<uint32_t> dest={0x07230203,1,2,3,4,5};
    std::vector<uint32_t> result;
    {m2vk::work::NativeShaderCache c(path);assert(!c.find(source.data(),source.size(),result));
    c.put(source.data(),source.size(),dest);assert(c.find(source.data(),source.size(),result)&&result==dest);}
    {m2vk::work::NativeShaderCache c(path);assert(c.find(source.data(),source.size(),result)&&result==dest);
    auto other=source;other[4]^=1;assert(!c.find(other.data(),other.size(),result));}
    {FILE* f=std::fopen(path,"r+b");assert(f);assert(!std::fseek(f,-1,SEEK_END));assert(std::fputc(255,f)!=EOF);std::fclose(f);}
    {m2vk::work::NativeShaderCache c(path);assert(!c.find(source.data(),source.size(),result));}
    std::remove(path);
    std::puts("V41: 30000 ring-window matches, missing-history rollback, exact shader cache and corruption checks passed");
}
