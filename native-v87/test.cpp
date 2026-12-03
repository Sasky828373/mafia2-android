#include "snapshot.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <thread>
int main(){
    using m2v87::Snapshot;
    std::mt19937 rng(87);
    for(unsigned i=0;i<20000;++i){
        std::vector<unsigned char> data(1+rng()%4096,42);
        Snapshot s;
        assert(s.capture(data.data(),data.size(),false));
        assert(s.matches(data.data(),data.size()));
        data[rng()%data.size()]^=1;
        assert(!s.matches(data.data(),data.size()));
        assert(!s.matches(data.data(),data.size()-1));
        s.clear();assert(!s.matches(data.data(),data.size()));
    }
    assert(Snapshot::liveBytes()==0);
    {
        unsigned char data[4]={1,2,3,4}; Snapshot a,b;
        assert(a.capture(data,4,false));b=a;
        assert(Snapshot::liveBytes()==8 && b.matches(data,4));
        Snapshot c(std::move(a));assert(c.matches(data,4) && !a.matches(data,4));
        b=std::move(c);assert(Snapshot::liveBytes()==4 && b.matches(data,4));
    }
    assert(Snapshot::liveBytes()==0);
    std::vector<unsigned char> large(2*1024*1024,73);
    std::array<Snapshot,5> s;
    assert(!s[0].capture(large.data(),large.size(),false));
    for(unsigned i=0;i<4;++i)assert(s[i].capture(large.data(),large.size(),true));
    assert(Snapshot::liveBytes()==8*1024*1024);
    assert(!s[4].capture(large.data(),large.size(),true));
    s[0].clear();assert(s[4].capture(large.data(),large.size(),true));
    assert(s[4].matches(large.data(),large.size()));
    large.back()^=1;assert(!s[4].matches(large.data(),large.size()));
    for(auto& x:s)x.clear();
    std::array<std::thread,8> workers;
    for(auto& t:workers)t=std::thread([&]{for(unsigned i=0;i<100;++i){Snapshot x;if(x.capture(large.data(),large.size(),true))assert(x.matches(large.data(),large.size()));assert(Snapshot::liveBytes()<=8*1024*1024);}});
    for(auto& t:workers)t.join();
    assert(Snapshot::liveBytes()==0);
    std::puts("V87: 20000 exact lock comparisons, large snapshot budget, concurrent reservations passed");
}
