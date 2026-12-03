#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <array>
#include <mutex>
#include <condition_variable>
#include <thread>
int main(){
    m2v98::MissCache miss; std::mt19937 rng(98);
    unsigned probes=0;
    auto lookup=[&](uint32_t t){if(miss.contains(t))return false;++probes;if(t&1)return true;miss.remember(t);return false;};
    for(unsigned i=0;i<100000;++i){uint32_t t=rng()%4096;assert(lookup(t)==bool(t&1));}
    miss={};probes=0;for(unsigned i=0;i<100000;++i)assert(!lookup(42));assert(probes==1);
    m2v98::WakeGate gate;unsigned signals=0;
    for(unsigned i=0;i<100000;++i){gate.signal([&]{++signals;});if(i%10==9)gate.recheck();}assert(signals==10000);
    std::mutex m;std::condition_variable cv;unsigned epoch=0,seen=0;
    std::thread worker([&]{std::unique_lock<std::mutex> l(m);while(seen<1000){cv.wait(l,[&]{gate.recheck();return epoch>seen;});seen=epoch;cv.notify_one();}});
    for(unsigned i=1;i<=1000;++i){std::unique_lock<std::mutex> l(m);epoch=i;for(unsigned j=0;j<20;++j)gate.signal([&]{cv.notify_one();});cv.wait(l,[&]{return seen==i;});}
    worker.join();std::puts("V98: 100000 exact lookup cases, repeated miss, 100000 wake requests, 1000 real handoffs passed");
}
