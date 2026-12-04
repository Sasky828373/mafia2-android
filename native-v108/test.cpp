#include "work.hpp"
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <unistd.h>
int main(){
    for(unsigned b=0;b<16;++b){
        const bool r=b&1,l=b&2,a=b&4,o=b&8;
        const auto p=m2v108::policy(r,l,a,o);
        assert(p.batch==(!r&&(l||(a&&!o))));
        assert(p.overwrite==(!r&&(l||(o&&!a))));
    }
    char path[]="/tmp/m2v108-cache-XXXXXX";
    int fd=mkstemp(path);assert(fd>=0);assert(close(fd)==0);
    {
        m2v108::AppendFile append;
        for(std::uint32_t i=0;i<10000;++i){
            std::uint32_t payload[2]={i,~i};
            assert(append.append(path,&i,sizeof(i),payload,sizeof(payload),nullptr,0));
            // A second reader can already see the complete flushed record.
            if(i%97==0){auto* f=std::fopen(path,"rb");assert(f);assert(std::fseek(f,0,SEEK_END)==0);assert(std::ftell(f)==static_cast<long>((i+1)*12));assert(std::fclose(f)==0);}
        }
    }
    auto* f=std::fopen(path,"rb");assert(f);
    for(std::uint32_t i=0;i<10000;++i){std::uint32_t v[3];assert(std::fread(v,sizeof(v),1,f)==1);assert(v[0]==i&&v[1]==i&&v[2]==~i);}
    assert(std::fgetc(f)==EOF);assert(std::fclose(f)==0);assert(unlink(path)==0);
    m2v108::AppendFile bad;std::uint32_t value=1;
    assert(!bad.append("/dev/full",&value,sizeof(value),nullptr,0,nullptr,0));
    assert(!bad.append(path,&value,sizeof(value),nullptr,0,nullptr,0));
    std::puts("V108: 16 render-policy cases, 10000 complete cache records, write failure handling passed");
}
