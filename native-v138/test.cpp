#include "fiber_cache.hpp"
#include <atomic>
#include <cassert>
#include <cstdio>
#include <mutex>
#include <random>
#include <thread>
#include <vector>
struct Fiber {unsigned id;};
int main(){
    std::array<Fiber,256> pool{};
    std::vector<Fiber*> slots;
    std::mutex mutex;
    for(unsigned i=0;i<pool.size();++i)pool[i].id=i;
    m2v138::StableFiberCache<Fiber> cache;
    unsigned slowCalls=0;
    auto slow=[&](unsigned i)->Fiber*{
        ++slowCalls;
        return i<slots.size()?slots[i]:nullptr;
    };
    assert(!cache.get(0,slow));
    slots.push_back(&pool[0]);
    assert(cache.get(0,slow)==&pool[0]);
    for(unsigned i=0;i<10000;++i)assert(cache.get(0,slow)==&pool[0]);
    assert(slowCalls==2);
    for(unsigned i=1;i<32;++i)slots.push_back(&pool[i]);
    assert(cache.get(16,slow)==&pool[16]);
    assert(cache.get(0,slow)==&pool[0]);
    // Four host threads independently cache permanent identities while
    // the registry grows. A miss may later become a valid index.
    std::atomic<bool> start{false};
    std::vector<std::thread> workers;
    for(unsigned n=0;n<4;++n)workers.emplace_back([&,n]{
        m2v138::StableFiberCache<Fiber> local;
        std::mt19937 rng(n+138);
        while(!start.load(std::memory_order_acquire))std::this_thread::yield();
        for(unsigned j=0;j<50000;++j){
            unsigned index=rng()%300;
            auto* p=local.get(index,[&](unsigned i)->Fiber*{
                std::lock_guard<std::mutex> lock(mutex);
                return i<slots.size()?slots[i]:nullptr;
            });
            if(p)assert(p==&pool[index] && p->id==index);
        }
    });
    start.store(true,std::memory_order_release);
    for(unsigned i=32;i<pool.size();++i){
        std::lock_guard<std::mutex> lock(mutex);
        slots.push_back(&pool[i]);
    }
    for(auto& thread:workers)thread.join();
    for(unsigned i=0;i<pool.size();++i)assert(cache.get(i,slow)==&pool[i]);
    std::puts("V138: stable positive fiber cache, collisions, late publication and concurrent growth passed");
}
