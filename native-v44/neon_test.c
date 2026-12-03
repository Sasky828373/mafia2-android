#include "v44_neon.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef void (*Binary)(uint8_t*,const uint8_t*,int);
typedef void (*Shift)(uint8_t*,uint64_t,int);
struct Bin {const char* name; Binary ref,arm;int minwidth;};
struct Sh {const char* name; Shift ref,arm;};
#define BIN(n,w) {#n,n,V44_##n,w}
#define SH(n) {#n,n,V44_##n}
static const struct Bin bins[]={
    BIN(VPmulUDQ,8),
    BIN(VPacksSWB,8),
    BIN(VPacksSDW,8),
    BIN(VPackUSWB,8),
    BIN(VPunpcklBW,8),
    BIN(VPunpckhBW,8),
    BIN(VPunpcklWD,8),
    BIN(VPunpckhWD,8),
    BIN(VPunpcklDQ,8),
    BIN(VPunpckhDQ,8),
    BIN(VPunpcklQDQ,16),
    BIN(VPunpckhQDQ,16),
};
static const struct Sh shifts[]={
    SH(VPsllW),
    SH(VPsllD),
    SH(VPsllQ),
    SH(VPsrlW),
    SH(VPsrlD),
    SH(VPsrlQ),
    SH(VPsraW),
    SH(VPsraD),
    SH(VPsrlDQ),
    SH(VPsllDQ),
};
static uint64_t rng=0x93216ff42ca3b8a7ull;
static uint64_t next(void) {
    rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;
    switch(rng&15) {
    case 0:return 0;
    case 1:return UINT64_MAX;
    case 2:return 0x8000800080008000ull;
    case 3:return 0x7fff7fff7fff7fffull;
    case 4:return 0x8080808080808080ull;
    default:return rng;
    }
}
static void check(const char* name,const uint8_t* a,const uint8_t* b,unsigned i,int n) {
    if(memcmp(a,b,32)) {
        fprintf(stderr,"%s mismatch trial=%u width=%d\n",name,i,n);
        exit(1);
    }
}
int main(void) {
    unsigned long long cases=0;
    for(unsigned i=0;i<6000;++i) {
        uint8_t a[32],b[32],x[32],y[32];
        for(unsigned j=0;j<4;++j) {
            uint64_t v=next();memcpy(a+8*j,&v,8);
            v=next();memcpy(b+8*j,&v,8);
        }
        const unsigned off=i%8;
        for(unsigned k=0;k<sizeof(bins)/sizeof(bins[0]);++k)
            for(int n=bins[k].minwidth;n<=16;n+=8) {
                memcpy(x,a,32);memcpy(y,a,32);
                bins[k].ref(x+off,b+off,n);bins[k].arm(y+off,b+off,n);
                check(bins[k].name,x,y,i,n);++cases;
                memcpy(x,a,32);memcpy(y,a,32);
                bins[k].ref(x+off,x+off,n);bins[k].arm(y+off,y+off,n);
                check(bins[k].name,x,y,i,n);++cases;
            }
        const uint64_t counts[]={0,1,7,8,15,16,17,31,32,33,63,64,65,255,256,UINT64_MAX,next(),i%80};
        for(unsigned k=0;k<sizeof(shifts)/sizeof(shifts[0]);++k)
            for(int n=8;n<=16;n+=8)
                for(unsigned j=0;j<sizeof(counts)/sizeof(counts[0]);++j) {
                    memcpy(x,a,32);memcpy(y,a,32);
                    shifts[k].ref(x+off,counts[j],n);shifts[k].arm(y+off,counts[j],n);
                    check(shifts[k].name,x,y,i,n);++cases;
                }
        for(int n=8;n<=16;n+=8) {
            if(VPmovmskB(a+off,n)!=V44_VPmovmskB(a+off,n)) return 2;
            ++cases;
        }
        const uint8_t imm=(uint8_t)i;
        memcpy(x,a,32);memcpy(y,a,32);
        VPshufW(x+off,b+off,imm);V44_VPshufW(y+off,b+off,imm);
        check("shuffle",x,y,i,8);++cases;
        memcpy(x,a,32);memcpy(y,a,32);
        VPshufW(x+off,x+off,imm);V44_VPshufW(y+off,y+off,imm);
        check("shuffle alias",x,y,i,8);++cases;
    }
    printf("V44: %llu differential vector/shift/guard cases passed\n",cases);
    return 0;
}
