#include "retirement.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <deque>
struct Grave{std::uint32_t frame;};
int main(){
    std::mt19937 rng(109);
    for(unsigned t=0;t<100000;++t){
        std::uint32_t now=t%2?std::uint32_t(rng()):std::uint32_t(t%5);
        std::vector<Grave> q;
        auto age=std::uint32_t(rng()%1000);
        const auto n=rng()%128;
        for(unsigned j=0;j<n;++j){q.push_back({std::uint32_t(now-age)});age-=std::min(age,std::uint32_t(rng()%32));}
        std::size_t ref=0;
        for(auto item:q)if(std::uint32_t(now-item.frame)>=3)++ref;
        assert(m2v109::readyPrefix(q,now,3,false)==ref);
        assert(m2v109::readyPrefix(q,now,3,true)==q.size());
        std::deque<Grave> pending(q.begin(),q.end());
        const auto remove=m2v109::readyPrefix(pending,now,3,false);
        assert(remove==ref);
        for(std::size_t i=0;i<remove;++i)pending.pop_front();
        assert(pending.size()==q.size()-ref);
        for(std::size_t i=0;i<pending.size();++i)assert(pending[i].frame==q[i+ref].frame);
    }
    std::vector<Grave> q{{0xfffffffeu},{0xffffffffu},{0},{1}};
    assert(m2v109::readyPrefix(q,1,3,false)==1);
    std::puts("V109: 100000 chronological retirement cases, including counter wraparound");
}
