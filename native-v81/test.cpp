#include "promote.hpp"
#include <algorithm>
#include <cassert>
#include <cstdio>
int main(){
    unsigned cases=0;
    std::array<unsigned,4> permutation{1,2,3,4};
    do {
        for(std::size_t i=0;i<=4;++i){
            auto got=permutation,expected=permutation;
            if(i<4)std::rotate(expected.begin(),expected.begin()+i,expected.begin()+i+1);
            m2vk::work::promoteCopyRecord(got,i);
            assert(got==expected);++cases;
        }
    }while(std::next_permutation(permutation.begin(),permutation.end()));
    std::array<unsigned,4> history{4,3,2,1};
    m2vk::work::promoteCopyRecord(history,3);
    for(std::size_t i=3;i>0;--i)history[i]=history[i-1];
    history[0]=5;
    assert((history==std::array<unsigned,4>{5,1,4,3}));
    std::printf("V81: %u exact reorder cases and hot-region retention passed\n",cases);
}
