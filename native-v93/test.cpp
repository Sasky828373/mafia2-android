#include "profile.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
int main(){
    using namespace m2vk::work;
    for(unsigned flags=0;flags<8;++flags){
        const auto p=selectShaderProfileV93(flags&1,flags&2,flags&4);
        const auto expected=(flags&1)?ShaderProfileV93::reference:
            (flags&4)?ShaderProfileV93::performance:
            (flags&2)?ShaderProfileV93::relaxedSize:ShaderProfileV93::reference;
        assert(p==expected);
    }
    assert(std::strcmp(shaderCacheV93(ShaderProfileV93::reference),shaderCacheV93(ShaderProfileV93::relaxedSize)));
    assert(std::strcmp(shaderCacheV93(ShaderProfileV93::reference),shaderCacheV93(ShaderProfileV93::performance)));
    assert(std::strcmp(shaderCacheV93(ShaderProfileV93::relaxedSize),shaderCacheV93(ShaderProfileV93::performance)));
    std::puts("V93: all eight mode combinations and three independent cache names passed");
}
