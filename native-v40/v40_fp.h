#pragma once
#include <stdint.h>
/* ARM64 FCMP returns N,Z,C,V = 1000,0110,0010,0011 for
   less/equal/greater/unordered. Preserve the existing guest model. */
static inline unsigned V40Condition(double a, double b) {
#if defined(__aarch64__)
    unsigned less, equal, unordered;
    __asm__("fcmp %d3, %d4\n\t"
            "cset %w0, mi\n\t"
            "cset %w1, eq\n\t"
            "cset %w2, vs"
            : "=&r"(less), "=&r"(equal), "=&r"(unordered)
            : "w"(a), "w"(b) : "cc");
    return (less | unordered) | (unordered << 1) | ((equal | unordered) << 2);
#else
    return (a != a || b != b) ? 7u : a < b ? 1u : a == b ? 4u : 0u;
#endif
}
static inline uint16_t V40StatusBits(unsigned flags) {
    return (uint16_t)(((flags & 1u) << 8) | ((flags & 2u) << 9) | ((flags & 4u) << 12));
}
