#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <map>
#include <random>
#include <array>
int main() {
    std::mt19937 rng(51);
    unsigned long long copies=0;
    for(unsigned n=0;n<=128;++n)for(unsigned s=0;s<48;++s)for(unsigned d=0;d<48;++d) {
        std::array<unsigned char,192> a{},b{};
        for(auto& c:a)c=static_cast<unsigned char>(rng());
        b=a;
        std::memmove(a.data()+d,a.data()+s,n);
        m2v51::move(b.data()+d,b.data()+s,n);
        assert(a==b);++copies;
    }
    using Key=std::pair<void*,std::uint32_t>;
    std::map<Key,std::uint64_t> m;
    m2v51::ShadowHot<std::uint64_t> hot;
    std::array<int,128> objects{};
    for(unsigned i=0;i<200000;++i) {
        void* p=&objects[rng()%objects.size()];
        std::uint32_t sub=rng()%16;
        if(i%11==0) {
            hot.forget(p);
            for(auto it=m.begin();it!=m.end();) {
                if(it->first.first==p)it=m.erase(it);else ++it;
            }
        } else {
            bool create=i%3==0;
            auto* actual=hot.get(m,p,sub,create);
            auto it=m.find({p,sub});
            assert((it==m.end())==(actual==nullptr));
            if(actual) {assert(actual==&it->second);*actual=i;}
            assert(hot.get(m,p,sub,false)==actual);
        }
    }
    std::printf("V51: %llu overlap/guard copy cases and 200000 cache/lifetime operations passed\n",copies);
}
