#include "large_mip.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
// Small-cache interface stand-in; tests here target the new large tier.
struct Small {
    struct View {unsigned char* data=nullptr;std::array<std::uint32_t,6>* valid=nullptr;
        bool known(unsigned f,unsigned m) const {return valid && f<6 && m<32 && ((*valid)[f]&(1u<<m));}
        void mark(unsigned f,unsigned m){if(valid&&f<6&&m<32)(*valid)[f]|=1u<<m;}};
    static bool eligible(std::size_t n){return n && n<=65536;}
    View findView(std::uint64_t,std::size_t){return {};}
    View acquirePartial(std::uint64_t,std::size_t){return {};}
    void remember(std::uint64_t,const void*,std::size_t){}
    bool rememberInitial(std::uint64_t,const void*,std::size_t){return true;}
    void forget(std::uint64_t){}
};
int main(){
    using Cache=m2vk::work::LargeMipShadow<Small>;
    Cache cache;std::vector<unsigned char> data(1024*1024,73);
    assert(!Cache::eligible(data.size(),false));assert(Cache::eligible(data.size(),true));
    assert(!cache.rememberInitial(1,data.data(),data.size(),false));
    assert(cache.rememberInitial(1,data.data(),data.size(),true));
    auto v=cache.findView(1,data.size(),true);assert(v.known(5,31)&&!std::memcmp(v.data,data.data(),data.size()));
    assert(cache.rememberInitial(2,data.data(),data.size(),true));
    assert(cache.findView(2,data.size(),true).data);
    assert(!cache.rememberInitial(3,data.data(),data.size(),true));
    cache.forget(1);assert(!cache.findView(1,data.size(),true).data);
    v=cache.acquirePartial(3,data.size(),true);assert(v.data&&!v.known(0,0));
    v.data[17]=42;v.mark(0,0);assert(cache.findView(3,data.size(),true).known(0,0));
    assert(!cache.findView(3,data.size(),true).known(0,1));
    std::mt19937 rng(88);
    for(unsigned i=0;i<10000;++i){
        const std::uint64_t id=4+rng()%17;const std::size_t n=65537+rng()%65536;
        data[0]=static_cast<unsigned char>(i);data[n-1]=static_cast<unsigned char>(i>>8);
        cache.remember(id,data.data(),n,true);
        auto hit=cache.findView(id,n,true);assert(hit.data&&hit.known(5,31)&&!std::memcmp(hit.data,data.data(),n));
        assert(!cache.findView(id,n+1,true).data);
        cache.forget(id);assert(!cache.findView(id,n,true).data);
    }
    std::puts("V88: 10000 large-tier exact copies, validity, eviction and disabled-mode checks passed");
}
