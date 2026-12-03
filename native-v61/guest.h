#pragma once
#include <cstdint>
#include <cstring>
#include <vector>
#include <cassert>
inline std::vector<unsigned char> memory;
inline std::uint64_t reads=0;
template<class T> inline T get(std::uint32_t addr) {
    assert(std::size_t(addr)+sizeof(T)<=memory.size());
    T v;
    std::memcpy(&v,memory.data()+addr,sizeof(T));
    ++reads;
    return v;
}
inline std::uint32_t R32(std::uint32_t a){return get<std::uint32_t>(a);}
inline std::uint16_t R16(std::uint32_t a){return get<std::uint16_t>(a);}
template<class T> inline void put(std::uint32_t addr,T v) {
    assert(std::size_t(addr)+sizeof(T)<=memory.size());
    std::memcpy(memory.data()+addr,&v,sizeof(T));
}
