#include "audio.hpp"
#include <cassert>
#include <cfenv>
#include <cstdio>
#include <random>
#include <limits>
#include <cstring>
static std::int16_t reference(float v,double scale) {
    long r=std::lrint(double(v)*scale);
    return static_cast<std::int16_t>(r>32767?32767:r< -32768?-32768:r);
}
int main() {
    const int modes[]={FE_TONEAREST,FE_DOWNWARD,FE_UPWARD,FE_TOWARDZERO};
    const float edges[]={0,-0.0f,0.5f,-0.5f,1.5f,-1.5f,32767,32767.5f,-32768,-32768.5f,
        2147483520.0f,-2147483648.0f,2147483648.0f,
        std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::denorm_min()};
    const double scales[]={1,32768,0.5,-1,1.5,0.0,1e20};
    std::mt19937 rng(52);
    unsigned long long cases=0;
    for(int mode:modes) {
        assert(std::fesetround(mode)==0);
        for(float v:edges)for(double scale:scales) {
            assert(reference(v,scale)==m2v52::clip(v,scale));++cases;
        }
        for(unsigned i=0;i<100000;++i) {
            const std::uint32_t bits=static_cast<std::uint32_t>(rng());
            float v;std::memcpy(&v,&bits,4);
            const double scale=scales[i%7];
            auto expected=reference(v,scale),actual=m2v52::clip(v,scale);
            if(expected!=actual) {
                std::fprintf(stderr,"V52 mismatch mode=%d bits=%08x scale=%a reference=%d actual=%d\n",mode,bits,scale,expected,actual);
                return 1;
            }
            ++cases;
        }
    }
    std::fesetround(FE_TONEAREST);
    std::printf("V52: %llu PCM clipping comparisons passed\n",cases);
}
