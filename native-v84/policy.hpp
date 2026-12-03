#pragma once
#include <cstddef>
namespace m2vk::work {
inline constexpr bool acceptShaderV84(std::size_t original,std::size_t candidate,bool performance) {
    if(original<5 || candidate<5)return false;
    if(candidate<original)return true;
    return performance && candidate-original<=original/4;
}
}
