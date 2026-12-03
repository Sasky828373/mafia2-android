#pragma once
#include <cstdint>
namespace m2v99 {
// Return-only predicate. A rejected plane makes all remaining comparisons
// irrelevant to the boolean result; do not use for crossing-mask callers.
template<class Four,class One>
inline std::uint32_t allUntilOutside(std::int32_t count,Four four,One one) {
    while(count>=4){if(!four())return 0;count-=4;}
    while(count>0){if(!one())return 0;--count;}
    return 1;
}
}
