#!/usr/bin/env python3
"""V99: boolean-only cull early-out and broader native x87 compares."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V99 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def host(root):
    p=root/"src/native/m2_imports.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v99_work.hpp")
    s=p.read_text()
    s=edit(s,'#include "v40_cull.h"','#include "v40_cull.h"\n#include "v99_work.hpp"')
    anchor='extern "C" void Native_016522a0(Ctx* c) {'
    s=edit(s,anchor,'''// Only the boolean-returning cull has no crossing-mask side effects.
static inline uint32_t V99CullBoxAll(const float* mn,const float* mx,const float* planes,int32_t count) {
#if defined(__aarch64__)
    static const bool enabled=native::SettingInt("cpu_early_cull",0)!=0;
    if(enabled && count>=8) {
        const m2v40::Box box(mn,mx);
        return m2v99::allUntilOutside(count,[&]{
            uint32x4_t inside,cross;
            box.four(planes,inside,cross);
            planes+=16;
            return vminvq_u32(inside)==UINT32_MAX;
        },[&]{
            float r,d;box.tail<true>(planes,r,d);
            planes+=4;
            return 0.0f<=d+r;
        });
    }
#endif
    return V40CullBoxAll(mn,mx,planes,count);
}
'''+anchor)
    s=edit(s,"native::Return(c, V40CullBoxAll(","native::Return(c, V99CullBoxAll(")
    p.write_text(s)
    # V40 applied selected main-engine chunks; V41 already covered all
    # physics/APEX chunks. Extend the very same comparison helper to
    # remaining main-engine users, without a new floating-point model.
    directory=root/"build/recomp/all"
    for name in ("v40_fp.h","v40_x87.h"):
        shutil.copyfile(HERE.parent/"native-v40"/name,directory/name)
    changed=0
    for p in directory.glob("part_*.c"):
        s=p.read_text()
        if '#include "v40_x87.h"' in s or not re.search(r"\bX87Compare(?:Status|FlagsL?)\(",s):
            continue
        p.write_text(edit(s,'#include "runtime_fp.h"','#include "runtime_fp.h"\n#include "v40_x87.h"'))
        changed+=1
    print(f"V99: {changed} additional main-engine chunks using existing native compare helper")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V98 CPUExtreme","Mafia2 Vulkan V99 NativeEngineCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
