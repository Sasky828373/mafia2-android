#pragma once
#include <atomic>
#include <cstddef>
namespace m2v91 {
// Changes are serialized by the existing query-table mutex.
class QueryGuard {
    std::atomic<std::size_t> active{0};
public:
    void set(bool& state,bool next) noexcept {
        if(state==next)return;
        if(next)active.fetch_add(1,std::memory_order_relaxed);
        else active.fetch_sub(1,std::memory_order_relaxed);
        state=next;
    }
    bool busy() const noexcept {return active.load(std::memory_order_relaxed)!=0;}
};
}
