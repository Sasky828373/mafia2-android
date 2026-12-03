# V45 NativeFloat

V45 adds explicit native AArch64 FRINT rounding instructions for x87 and SSE integer conversions and native bit-exact normal extended-format conversions, including double subnormal encoding. The existing x87 model is double precision; it is not changed. Default rounding follows host FPCR as the original nearbyint does, explicit x87 rounding directions retain their semantics, invalid conversions retain the integer-indefinite values. Canonical extended-format loads bypass ldexp, unusual encodings keep the original arithmetic. Guest memory access order and widths are unchanged.

All actual generated users of the eight helper functions across nine modules are remapped; other generated chunks retain the existing cache. The test compares 4.4 million results across four host rounding modes, four guest modes, signed zero, NaN, infinities, extreme integer ranges and arbitrary 80-bit encodings on host and ARM64 QEMU. This is a numerical-equivalence test, not a physical-device speed measurement.

V39–V44 and their tests remain. No graphics, shader quality, physics quality, thermal policy or driver changes. No claim that every x86 operation or shader translation is eliminated.

V46 correction: V45 CI run 47126246684 failed the host store80 test at trial 14 (infinity). Preserve the original store routine for zero, subnormal, NaN and infinity; use native bit construction only for finite normal values. Keep all existing tests and add exact byte diagnostics on a mismatch. The corrected build has not yet been validated.
