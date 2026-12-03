#pragma once
#include "v40_fp.h"
static inline void V40CompareStatus(Ctx* c, double a, double b) {
    c->fpu_sw = (uint16_t)((c->fpu_sw & ~0x4700u) | V40StatusBits(V40Condition(a,b)));
}
static inline void V40CompareFlags(Ctx* c, double a, double b) {
    unsigned f = V40Condition(a,b);
    c->zf = (f >> 2) & 1u; c->pf = (f >> 1) & 1u; c->cf = f & 1u;
    c->of = c->sf = c->af = 0;
}
static inline void V40CompareFlagsL(RFlags* c, double a, double b) {
    unsigned f = V40Condition(a,b);
    c->zf = (f >> 2) & 1u; c->pf = (f >> 1) & 1u; c->cf = f & 1u;
    c->of = c->sf = c->af = 0;
}
#define X87CompareStatus V40CompareStatus
#define X87CompareFlags V40CompareFlags
#define X87CompareFlagsL V40CompareFlagsL
