#include "path.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <set>
#include <map>
static std::string reference(const std::string& path) {
    std::vector<std::string> parts;
    std::string drive=path.substr(0,2);
    std::size_t i=2;
    while(i<=path.size()) {
        auto j=path.find_first_of("\\/",i);
        if(j==std::string::npos)j=path.size();
        auto p=path.substr(i,j-i);
        if(p=="..") {if(!parts.empty())parts.pop_back();}
        else if(!p.empty()&&p!=".")parts.push_back(p);
        i=j+1;
    }
    for(auto& p:parts)drive+="\\"+p;
    if(parts.empty())drive+="\\";
    return drive;
}
int main() {
    std::mt19937 rng(50);
    const std::string tokens[]={".","..","a","PC","sds_en","","...","hello world","\\","/","//","\\\\","long_filename_with_spaces.sds"};
    for(unsigned i=0;i<200000;++i) {
        std::string p=i%13==0?"":i%17==0?"C":"C:";
        for(unsigned j=0,n=rng()%30;j<n;++j) {
            p+=tokens[rng()%(sizeof(tokens)/sizeof(tokens[0]))];
            p+=rng()%2?'\\':'/';
        }
        assert(m2v50::normalize(p)==reference(p));
    }
    std::set<std::string> existing{"/game/pc/sds_en/traffic/cars.sds","/game/PC/Other"};
    std::map<std::string,std::string> corrected{{"/game/pc/sds_en/Traffic","traffic"}};
    unsigned checks=0,walks=0;
    auto exists=[&](const std::string& p){++checks;return existing.count(p)!=0;};
    auto match=[&](const std::string& dir,const std::string& part){++walks;auto i=corrected.find(dir+"/"+part);return i==corrected.end()?part:i->second;};
    assert(m2v50::resolve("/game","\\pc\\sds_en\\traffic\\cars.sds",exists,match)=="/game/pc/sds_en/traffic/cars.sds");
    assert(checks==1&&walks==0);
    checks=walks=0;
    assert(m2v50::resolve("/game","\\pc\\sds_en\\Traffic\\cars.sds",exists,match)=="/game/pc/sds_en/traffic/cars.sds");
    assert(checks==1&&walks==4);
    checks=walks=0;
    assert(m2v50::resolve("/game","\\new.sds",exists,match)=="/game/new.sds");
    assert(checks==0&&walks==1);
    existing.clear();checks=walks=0;
    assert(m2v50::resolve("/game","\\pc\\sds_en\\traffic\\cars.sds",exists,match)=="/game/pc/sds_en/traffic/cars.sds");
    assert(checks==1&&walks==4);
    assert(m2v50::resolve("/game","\\\\",exists,match)=="/game");
    std::puts("V50: 200000 exact path normalization checks and resolver fast/fallback checks passed");
}
