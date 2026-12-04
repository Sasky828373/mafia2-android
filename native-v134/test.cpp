#include "event.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    std::mt19937 rng(134);
    for(bool manual:{false,true}){
        bool original=false,optimized=false;
        unsigned signals=0,actual=0,expected=0;
        for(unsigned i=0;i<100000;++i){
            switch(rng()%5){
            case 0:case 1:case 2:
                ++signals;expected+=!original;original=true;
                m2v134::setEvent(optimized,[&]{++actual;});
                break;
            case 3: original=optimized=false;break;
            case 4:
                assert(original==optimized);
                if(!manual&&original)original=optimized=false;
                break;
            }
            assert(original==optimized&&actual==expected);
        }
        assert(actual<signals);
    }
    std::puts("V134: 200000 manual/auto event state-transition checks passed");
}
