#pragma once
#include <cstddef>
#include <cstdint>
namespace m2v109 {
// Append order is chronological under the host mutex; now is captured
// after taking that same mutex. Unsigned subtraction supports wraparound.
inline constexpr bool ready(std::uint32_t now,std::uint32_t then,std::uint32_t delay) {
    return std::uint32_t(now-then)>=delay;
}
template<class Queue>
std::size_t readyPrefix(const Queue& q,std::uint32_t now,std::uint32_t delay,bool all){
    if(all)return q.size();
    std::size_t n=0;
    for(const auto& item:q){
        if(!ready(now,item.frame,delay))break;
        ++n;
    }
    return n;
}
}
