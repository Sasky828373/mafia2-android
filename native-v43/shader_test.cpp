#include "shader_cache.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
    const char* path="v43-native-spirv-test.bin";
    std::remove(path);
    const std::vector<uint32_t> a={0x07230203,1,2,3,4,5,6,7};
    auto b=a;b[7]=19;
    const std::vector<uint32_t> optimized={0x07230203,1,2,3,4,5};
    std::vector<uint32_t> out;
    {
        m2vk::work::NativeShaderCache c(path);
        assert(!c.find(a.data(),a.size(),out));
        c.put(a.data(),a.size(),{});
        assert(c.find(a.data(),a.size(),out)&&out==a);
        c.put(b.data(),b.size(),optimized);
        assert(c.find(b.data(),b.size(),out)&&out==optimized);
    }
    {
        m2vk::work::NativeShaderCache c(path);
        assert(c.find(a.data(),a.size(),out)&&out==a);
        assert(c.find(b.data(),b.size(),out)&&out==optimized);
        auto missing=a;missing[2]^=1;
        assert(!c.find(missing.data(),missing.size(),out));
    }
    // Only the input words and 24-byte record header for the no-op entry.
    FILE* f=std::fopen(path,"rb");assert(f);
    assert(std::fseek(f,0,SEEK_END)==0);
    assert(std::ftell(f)==static_cast<long>(48+4*(a.size()+b.size()+optimized.size())));
    std::fclose(f);std::remove(path);
    std::puts("V43: persistent exact optimized and no-op shader records verified");
}
