#include "v43_neon.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef void (*Op)(uint8_t*,const uint8_t*,int);
struct Entry { const char* name; Op ref, arm; };
#define ENTRY(n) {#n,n,V43_##n}
static const struct Entry tests[]={
    ENTRY(VPaddB),
    ENTRY(VPaddW),
    ENTRY(VPaddD),
    ENTRY(VPaddQ),
    ENTRY(VPsubB),
    ENTRY(VPsubW),
    ENTRY(VPsubD),
    ENTRY(VPsubQ),
    ENTRY(VPaddSB),
    ENTRY(VPaddSW),
    ENTRY(VPaddUSB),
    ENTRY(VPaddUSW),
    ENTRY(VPsubSB),
    ENTRY(VPsubSW),
    ENTRY(VPsubUSB),
    ENTRY(VPsubUSW),
    ENTRY(VPmullW),
    ENTRY(VPcmpeqB),
    ENTRY(VPcmpeqW),
    ENTRY(VPcmpeqD),
    ENTRY(VPcmpgtB),
    ENTRY(VPcmpgtW),
    ENTRY(VPcmpgtD),
    ENTRY(VPminUB),
    ENTRY(VPmaxUB),
    ENTRY(VPminSW),
    ENTRY(VPmaxSW),
    ENTRY(VPavgB),
    ENTRY(VPavgW),
    ENTRY(VPand),
    ENTRY(VPandn),
    ENTRY(VPor),
    ENTRY(VPxor),
    ENTRY(VPmulhW),
    ENTRY(VPmulhUW),
    ENTRY(VPmaddWD),
    ENTRY(VPsadBW),
};
static uint64_t state=0x5df9300ae00d0e01ull;
static uint64_t random64(void) {
    state^=state<<13;state^=state>>7;state^=state<<17;
    switch(state&15) {
    case 0:return 0;
    case 1:return UINT64_MAX;
    case 2:return 0x8000800080008000ull;
    case 3:return 0x7fff7fff7fff7fffull;
    case 4:return 0x8080808080808080ull;
    default:return state;
    }
}
int main(void) {
    unsigned long long cases=0;
    for(unsigned i=0;i<12000;++i) {
        uint8_t a[32],b[32],x[32],y[32];
        for(unsigned j=0;j<4;++j) {
            uint64_t v=random64();memcpy(a+8*j,&v,8);
            v=random64();memcpy(b+8*j,&v,8);
        }
        for(unsigned k=0;k<sizeof(tests)/sizeof(tests[0]);++k) {
            for(int n=8;n<=16;n+=8) {
                unsigned off=i%8;
                memcpy(x,a,32);memcpy(y,a,32);
                tests[k].ref(x+off,b+off,n);
                tests[k].arm(y+off,b+off,n);
                if(memcmp(x,y,32)) {
                    fprintf(stderr,"%s mismatch width=%d case=%u\n",tests[k].name,n,i);
                    return 1;
                }
                ++cases;
                memcpy(x,a,32);memcpy(y,a,32);
                tests[k].ref(x+off,x+off,n);
                tests[k].arm(y+off,y+off,n);
                if(memcmp(x,y,32)) {
                    fprintf(stderr,"%s alias mismatch width=%d case=%u\n",tests[k].name,n,i);
                    return 1;
                }
                ++cases;
            }
        }
    }
#ifdef __aarch64__
    printf("V43 ARM64 NEON: %llu exact cases including alias, alignment and guard bytes\n",cases);
#else
    printf("V43 scalar harness: %llu cases\n",cases);
#endif
    return 0;
}
