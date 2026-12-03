#include "work.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
static std::string reference(const std::string& path) {
    std::vector<std::string> parts;
    std::string drive=path.substr(0,2);
    std::size_t i=2;
    while(i<=path.size()){
        auto j=path.find_first_of("\\/",i);
        if(j==std::string::npos)j=path.size();
        std::string p=path.substr(i,j-i);
        if(p==".."){if(!parts.empty())parts.pop_back();}
        else if(!p.empty()&&p!=".")parts.push_back(p);
        i=j+1;
    }
    std::string r=drive;
    for(auto& p:parts)r+="\\"+p;
    if(parts.empty())r+="\\";
    return r;
}
int main(){
    std::mt19937 rng(103);
    const char* parts[]={"",".","..","pc","sds_ru","very-long-component-for-heap-allocation","foo.bar","...","A:B"};
    for(unsigned i=0;i<100000;++i){
        std::string p=i%9==0?"":i%7==0?"A":"C:";
        const auto n=rng()%40;
        for(unsigned j=0;j<n;++j){if(rng()%5)p+=rng()%2?'\\':'/';p+=parts[rng()%9];}
        assert(m2v103::normalize(p)==reference(p));
    }
    unsigned reads=0,clocks=0,reports=0;
    for(unsigned i=0;i<100000;++i){
        const bool enabled=i&1;
        const long expected=i%3==0?-1:i%3==1?0:4096;
        auto r=m2v103::readMeasured(enabled,[&]{++reads;errno=EIO;return expected;},[&]{++clocks;errno=EINVAL;return clocks;},[&](long got,unsigned ticks){assert(got==expected&&ticks==1);++reports;errno=ENOMEM;});
        assert(r.bytes==expected&&r.error==(expected<0?EIO:0));
    }
    assert(reads==100000&&clocks==100000&&reports==50000);
    std::printf("V103: 100000 exact path cases and 100000 read cases passed; 50000 normal reads avoided 100000 clock calls and 50000 reports\n");
}
