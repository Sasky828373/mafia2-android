#include "v45_fp.h"
#include <fenv.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint8_t* RecompMemoryBase;
static uint64_t seed=0x829af723eea91235ull;
static uint64_t next(void) {
    seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;
}
static double asdouble(uint64_t b) {
    double v;memcpy(&v,&b,8);return v;
}
static int same(double a,double b) {
    uint64_t x,y;memcpy(&x,&a,8);memcpy(&y,&b,8);
    return x==y || (isnan(a)&&isnan(b)&&!!signbit(a)==!!signbit(b));
}
static void check(int ok,const char* label,unsigned i) {
    if(!ok){fprintf(stderr,"V45 %s mismatch at %u\n",label,i);exit(1);}
}
int main(void) {
    uint8_t bytes[64]={0};RecompMemoryBase=bytes;
    const int modes[]={FE_TONEAREST,FE_DOWNWARD,FE_UPWARD,FE_TOWARDZERO};
    const double edges[]={0,-0.0,0.5,-0.5,1.5,-1.5,2.5,-2.5,32767.5,-32768.5,
        2147483647.5,-2147483648.5,9223372036854775808.0,-9223372036854775808.0,
        INFINITY,-INFINITY,NAN};
    unsigned long long cases=0;
    for(unsigned mode=0;mode<4;++mode) {
        check(fesetround(modes[mode])==0,"host rounding",mode);
        for(unsigned i=0;i<50000;++i) {
            double v=i<sizeof(edges)/sizeof(edges[0])?edges[i]:asdouble(next());
            for(unsigned rc=0;rc<4;++rc) {
                Ctx c={0};c.fpu_cw=(uint16_t)(rc<<10);
                check(same(X87RoundRC(&c,v),V45_X87RoundRC(&c,v)),"round",i);
                check(X87ToInt16(&c,v)==V45_X87ToInt16(&c,v),"i16",i);
                check(X87ToInt32(&c,v)==V45_X87ToInt32(&c,v),"i32",i);
                check(X87ToInt64(&c,v)==V45_X87ToInt64(&c,v),"i64",i);
                cases+=4;
            }
            check(RecompRoundToInt(v)==V45_RecompRoundToInt(v),"default i32",i);
            check(RecompRoundToInt64(v)==V45_RecompRoundToInt64(v),"default i64",i);
            cases+=2;
            memset(bytes,0xa5,sizeof(bytes));
            RecompStoreF80(8,v);V45_RecompStoreF80(32,v);
            if(memcmp(bytes+8,bytes+32,10)) {
                fprintf(stderr,"V45 store80 hostmode=%u trial=%u value=%a reference=",mode,i,v);
                for(unsigned j=0;j<10;++j)fprintf(stderr,"%02x",(unsigned)bytes[8+j]);
                fprintf(stderr," native=");
                for(unsigned j=0;j<10;++j)fprintf(stderr,"%02x",(unsigned)bytes[32+j]);
                fputc('\n',stderr);
                return 1;
            }
            check(bytes[7]==0xa5&&bytes[18]==0xa5&&bytes[31]==0xa5&&bytes[42]==0xa5,"guard80",i);
            check(same(RecompLoadF80(8),V45_RecompLoadF80(8)),"canonical load80",i);
            cases+=3;
            uint64_t m=next();uint16_t e=(uint16_t)next();
            W64(8,m);W16(16,e);
            check(same(RecompLoadF80(8),V45_RecompLoadF80(8)),"arbitrary load80",i);
            ++cases;
        }
    }
    fesetround(FE_TONEAREST);
    printf("V45: %llu float, integer conversion and extended format checks passed\n",cases);
    return 0;
}
