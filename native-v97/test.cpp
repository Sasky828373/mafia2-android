#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <future>
#include <limits>
#include <random>
#include <thread>
int main(){
    using namespace m2v97;
    std::mt19937 rng(97);
    for(unsigned i=0;i<100000;++i){
        const std::size_t n=rng()%(5*MiB),u=rng()%(40*MiB),l=rng()%(10*MiB);
        const bool en=i&1,dyn=i&2;
        assert(largeShadow(en,dyn,n,u,l)==(en&&dyn&&n>MiB&&n<=4*MiB&&u+n<=Total&&l+n<=Large));
    }
    assert(!largeShadow(true,true,2*MiB,std::numeric_limits<std::size_t>::max(),0));
    assert(largeShadow(true,true,4*MiB,28*MiB,4*MiB));
    assert(!largeShadow(true,true,4*MiB,28*MiB+1,4*MiB));
    TargetWake wake;std::mutex mutex;bool pending=false;
    for(unsigned i=0;i<100;++i){
        std::promise<void> entered;auto ready=entered.get_future();
        std::thread waiter([&]{std::unique_lock<std::mutex> lock(mutex);entered.set_value();assert(wake.wait(lock,7,UINT32_MAX,[&]{return pending;}));pending=false;});
        ready.get();{std::lock_guard<std::mutex> lock(mutex);wake.notify(8);pending=true;wake.notify(7);}waiter.join();
    }
    unsigned checks=0;
    {std::unique_lock<std::mutex> lock(mutex);assert(!wake.wait(lock,7,120,[&]{++checks;return false;}));assert(!wake.wait(lock,7,0,[]{return false;}));pending=true;assert(wake.wait(lock,7,0,[&]{return pending;}));}
    std::printf("V97: 100000 budget decisions, 100 targeted notifications, zero-time/timeout checks; 120 ms idle predicate checks=%u\n",checks);
}
