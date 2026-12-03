#pragma once
#include <array>
#include <cstddef>
namespace m2vk::work {
template<class Record,std::size_t N>
inline void promoteCopyRecord(std::array<Record,N>& records,std::size_t index) {
    if(index==0 || index>=N)return;
    const auto hit=records[index];
    for(auto i=index;i>0;--i)records[i]=records[i-1];
    records[0]=hit;
}
}
