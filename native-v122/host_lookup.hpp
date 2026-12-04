#pragma once
#include <atomic>
#include <cstdint>
namespace m2v122 {
template<class FindChunk>
inline bool checkedLookup(std::uint32_t index,std::uint32_t published,
                          std::uint32_t bits,std::uint32_t mask,
                          FindChunk findChunk,void*& value){
    value=nullptr;
    if(index>=published)return false;
    auto* chunk=findChunk(index>>bits);
    if(!chunk)return false;
    // A published but released slot is valid and contains nullptr.
    value=chunk[index&mask].load(std::memory_order_acquire);
    return true;
}
}
