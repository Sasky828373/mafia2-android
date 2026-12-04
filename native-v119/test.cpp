#include "state.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(119);
    bool known=false,stencilKnown=false;
    unsigned old=7,fast=7,of=0,ob=0,nf=0,nb=0;
    unsigned baseline=0,optimized=0,stencilOld=0,stencilNew=0;
    for(unsigned i=0;i<200000;++i){
        if(i%257==0){known=false;stencilKnown=false;}
        const bool active=(rng()%3)!=0;
        const unsigned desired=rng()%8;
        const auto ref=m2v119::depthCompare(active,known,true,desired,7u,old);
        const auto next=m2v119::depthCompare(active,known,false,desired,7u,fast);
        if(!known||ref!=old)++baseline;
        if(!known||next!=fast)++optimized;
        old=ref;fast=next;known=true;
        if(active)assert(old==desired && fast==desired);
        const unsigned front=rng()%8,back=rng()%8;
        const auto referenceEmit=[&](unsigned mask,unsigned value){
            ++stencilOld;if(mask&1)of=value;if(mask&2)ob=value;
        };
        const auto fastEmit=[&](unsigned mask,unsigned value){
            ++stencilNew;if(mask&1)nf=value;if(mask&2)nb=value;
        };
        m2v119::stencil(stencilKnown,true,of,ob,front,back,referenceEmit);
        m2v119::stencil(stencilKnown,false,nf,nb,front,back,fastEmit);
        stencilKnown=true;
        assert(of==front&&ob==back&&nf==front&&nb==back);
    }
    assert(optimized<=baseline && stencilNew<=stencilOld);
    unsigned countOld=0,countNew=0;
    known=false;old=fast=7;
    // Alternating active LEQUAL and depth-disabled draws.
    for(unsigned i=0;i<1000;++i){
        bool active=(i%2)==0;
        auto a=m2v119::depthCompare(active,known,true,3u,7u,old);
        auto b=m2v119::depthCompare(active,known,false,3u,7u,fast);
        countOld+=!known||old!=a;countNew+=!known||fast!=b;
        old=a;fast=b;known=true;
        if(active)assert(fast==3);
    }
    assert(countOld==1000 && countNew==1);
    std::printf("V119: 200000 exact state transitions; depth %u -> %u, stencil %u -> %u; alternating compare %u -> %u\n",baseline,optimized,stencilOld,stencilNew,countOld,countNew);
}
