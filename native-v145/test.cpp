#include "policy.hpp"
#include <cassert>
#include <cstdio>
int main(){
    using namespace m2v145;
    unsigned allowed=0;
    for(unsigned f=0;f<8192;++f){
        auto b=[&](unsigned i){return bool(f&(1u<<i));};
        Draw d{b(0),b(1),b(2),b(3),b(4),b(5),b(6),b(7),b(8),b(9),b(10),b(11),b(12)};
        const bool ref=b(0)&&!b(1)&&b(2)&&b(3)&&!b(4)&&!b(5)&&!b(6)&&!b(7)&&b(8)&&(b(9)||b(10))&&!b(11)&&!b(12);
        assert(early(d)==ref);allowed+=ref;
    }
    assert(allowed==3);
    std::puts("V145: all 8192 early-alpha policy combinations");
}
