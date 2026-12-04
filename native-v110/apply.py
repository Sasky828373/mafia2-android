#!/usr/bin/env python3
"""V110: exact NEON two-plane remainder for native culling."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V110 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/v40_cull.h"
    shutil.copyfile(HERE/"cull_tail.hpp",p.parent/"v110_cull_tail.hpp")
    edit(p,'#include "m2_cull.h"','#include "m2_cull.h"\n#include "v110_cull_tail.hpp"')
    edit(p,"    if (mask>=8) {","    if (mask>=2) {")
    edit(p,'''        // shift can be 32 only when mask has become zero.
        for(;mask;mask>>=1,planes+=4,++shift) {''','''        // A two-plane remainder uses one bounded 8-float NEON load.
        if(mask>=2) {
            const auto v=m2v110::two<false>(box.c,box.e,planes);
            any|=uint32_t(v.cross)<<shift;
            all &= uint32_t(v.inside==3);
            mask>>=2;shift+=2;planes+=8;
        }
        // shift can be 32 only when mask has become zero.
        for(;mask;mask>>=1,planes+=4,++shift) {''')
    edit(p,"    if(count>=4) {","    if(count>=2) {")
    edit(p,'''        uint32_t all=vminvq_u32(allLanes)==UINT32_MAX;
        for(;count>0;--count,planes+=4) {''','''        uint32_t all=vminvq_u32(allLanes)==UINT32_MAX;
        if(count>=2) {
            const auto v=m2v110::two<true>(box.c,box.e,planes);
            all &= uint32_t(v.inside==3);
            count-=2;planes+=8;
        }
        for(;count>0;--count,planes+=4) {''')
    print("V110: native two-plane SIMD tail, original comparison and crossing masks")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V109 NativeRetirement","Mafia2 Vulkan V110 NativeCull",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
