#!/usr/bin/env python3
"""V42 native Adler-32, bounded DEFLATE work, and I/O fixes."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(path,old,new,n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))
def decoder(p):
    # Refill exactly two bytes when the reference loop would need both.
    # Preserve the input cursor, partial input and rollback semantics.
    edit(p,'''        while (bits < n) {
            if (!remaining) return false;''','''        if (n > bits && n-bits > 8 && remaining >= 2 && bits <= 16) {
            std::uint16_t pair;
            std::memcpy(&pair,input,2);
            hold |= std::uint32_t(pair) << bits;
            input += 2; remaining -= 2; bits += 16;
        }
        while (bits < n) {
            if (!remaining) return false;''')
    edit(p,'''    unsigned copied=std::min(distance,length);''','''    if (distance == 2 || distance == 4 || distance == 8) {
        // Exact periodic 8-byte word. No load past the valid history,
        // and no store beyond the requested output length.
        std::uint64_t pattern=0;
        std::memcpy(&pattern,out-distance,distance);
        if (distance==2) pattern*=0x0001000100010001ull;
        else if (distance==4) pattern|=pattern<<32;
        while (length>=8) {
            std::memcpy(out,&pattern,8); out+=8; length-=8;
        }
        if (length) std::memcpy(out,&pattern,length);
        return;
    }
    unsigned copied=std::min(distance,length);''')
    edit(p,'''    const auto at=(window.write+window.size-static_cast<unsigned>(need))%window.size;''','''    // The sum is below 2*size, so a conditional subtraction replaces
    // integer division even when the ring size is not a power of two.
    auto at=window.write+window.size-static_cast<unsigned>(need);
    if (at>=window.size) at-=window.size;''')
def renderer(root):
    decoder(root/"tests/v35_inflate.hpp")
    p=root/"src/renderer.cpp"
    # The cache is optional, and malformed/non-word-aligned input must not
    # be rounded down into a valid cached shader identity.
    edit(p,'''        if (!original.pNext && !original.flags && original.pCode &&
            disk.find(''','''        if (!original.pNext && !original.flags && original.pCode &&
            original.codeSize % sizeof(std::uint32_t) == 0 &&
            disk.find(''')
    edit(p,'''                    if (!original.pNext && !original.flags) {
                        try { disk.put(''','''                    if (!original.pNext && !original.flags &&
                        original.codeSize % sizeof(std::uint32_t) == 0) {
                        try { disk.put(''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V41 NativePaths","Mafia2 Vulkan V42 NativeChecksum",2)
def host(root):
    p=root/"src/native/m2_imports.cpp"
    shutil.copyfile(HERE/"adler.hpp",p.parent/"v42_adler.hpp")
    edit(p,'#include "m2_inflate35.h"','#include "m2_inflate35.h"\n#include "v42_adler.hpp"')
    decoder(p.parent/"m2_inflate35.h")
    # Verified V37 AArch64 symbol f_006141c0: cdecl adler32(adler,buf,len),
    # modulus 65521, 5552-byte block, low/high 16-bit accumulators.
    # Avoid replacing unusual arguments or stack-aliasing calls.
    with p.open("a") as out:
        out.write(r'''
extern "C" int Gate_Adler42(Ctx* c) {
    static const bool enabled = native::SettingInt("v42_native_adler",1)!=0;
    if (!enabled) return 0;
    const uint32_t a=native::Arg(c,0), buf=native::Arg(c,1), len=native::Arg(c,2);
    if (!buf || len<16 || len>64u*1024*1024 ||
        (a&65535u)>=65521u || (a>>16)>=65521u ||
        uint64_t(buf)+len>UINT32_MAX || c->esp<64 || c->esp>UINT32_MAX-16)
        return 0;
    if (uint64_t(buf)<uint64_t(c->esp)+16 && uint64_t(c->esp)-64<uint64_t(buf)+len)
        return 0;
    const auto result=m2v42::adler32(a,native::Ptr<const uint8_t>(buf),len);
    native::Return(c,result,0);
    return 1;
}
''')
    pattern=re.compile(r"\bvoid f_006141c0\(Ctx\* c\)\s*\{")
    hits=[]
    for f in (root/"build/recomp/all").glob("part_*.c"):
        s=f.read_text()
        m=pattern.search(s)
        if m:
            hits.append(f)
            f.write_text(s[:m.end()]+'\n    { extern int Gate_Adler42(Ctx*); if (Gate_Adler42(c)) return; }\n'+s[m.end():])
    if len(hits)!=1:
        raise RuntimeError(f"V42 expected one verified Adler-32 entry: {hits}")
    p=root/"src/native/kernel32.cpp"
    # The max is statistical, not synchronization. No sequentially
    # consistent ordering is required for it.
    edit(p,'''    for (uint64_t m = g_io.max_us.load(); us > m && !g_io.max_us.compare_exchange_weak(m, us);) {''',
         '''    for (uint64_t m = g_io.max_us.load(std::memory_order_relaxed);
         us > m && !g_io.max_us.compare_exchange_weak(m, us, std::memory_order_relaxed);) {''')
    edit(p,'''        static uint32_t wlo = 0, whi = 0;
        static bool wparsed = false;
        if (!wparsed) {
            wparsed = true;
            if (const char* w = getenv("MAFIA2RE_WATCH")) sscanf(w, "%x,%x", &wlo, &whi);
        }''','''        // Thread-safe initialization; diagnostic reads cannot race.
        struct Watch { uint32_t lo=0, hi=0; };
        static const Watch watch = [] {
            Watch result;
            if (const char* w = getenv("MAFIA2RE_WATCH"))
                sscanf(w, "%x,%x", &result.lo, &result.hi);
            return result;
        }();
        const uint32_t wlo=watch.lo, whi=watch.hi;''')
    edit(p,'''if (whi && r > 0 && buf < whi && buf + uint32_t(r) > wlo)''',
         '''if (whi && r > 0 && buf < whi && uint64_t(buf) + uint64_t(r) > wlo)''')
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
