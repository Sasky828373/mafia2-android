#pragma once
namespace m2vk::work {
enum class ShaderProfileV93 { reference, relaxedSize, performance };
inline constexpr ShaderProfileV93 selectShaderProfileV93(bool reference,bool relaxed,bool performance) {
    return reference ? ShaderProfileV93::reference :
        performance ? ShaderProfileV93::performance :
        relaxed ? ShaderProfileV93::relaxedSize : ShaderProfileV93::reference;
}
inline constexpr const char* shaderCacheV93(ShaderProfileV93 profile) {
    switch(profile) {
    case ShaderProfileV93::performance:return "mafia2-v93-performance-spirv.bin";
    case ShaderProfileV93::relaxedSize:return "mafia2-v84-performance-spirv.bin";
    default:return "mafia2-v43-native-spirv.bin";
    }
}
}
