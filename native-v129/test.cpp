#include "policy.hpp"
#include <cassert>
#include <cstdio>
int main() {
    unsigned accepted=0;
    for(unsigned b=0;b<8;++b)
        for(unsigned mask=0;mask<256;++mask) {
            const bool sole=b&1,opaque=b&2,writes=b&4;
            const bool v=m2v129::opaqueAlphaNoOutput(sole,opaque,mask,writes);
            assert(v==(b==3&&mask==8));
            accepted+=v;
        }
    assert(accepted==1);
    std::puts("V129: 2048 bridge-policy combinations; only exact alpha-only opaque single target without writes accepted");
}
