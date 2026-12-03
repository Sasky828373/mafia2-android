#pragma once
#include <cstddef>
namespace m2v89 {
constexpr std::size_t Total=32u*1024*1024, Small=4u*1024*1024;
constexpr bool eligible(std::size_t n,std::size_t used,std::size_t smallUsed,bool enableSmall) {
    if(n<256 || n>1024u*1024 || used>Total || n>Total-used)return false;
    if(n>=4096)return true;
    return enableSmall && smallUsed<=Small && n<=Small-smallUsed;
}
}
