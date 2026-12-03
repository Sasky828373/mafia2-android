#!/usr/bin/env python3
"""V40 native math on verified hot translated code, with unchanged guest ABI."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent

def edit(path, old, new, n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))

def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V39 NativeStream","Mafia2 Vulkan V40 NativeMath",2)

def host(root):
    p=root/"src/native/m2_imports.cpp"
    shutil.copyfile(HERE/"v40_cull.h",p.parent/"v40_cull.h")
    edit(p,'#include "m2_cull.h"','#include "m2_cull.h"\n#include "v40_cull.h"')
    edit(p,"uint32_t r = M2CullBox(","uint32_t r = V40CullBox(")
    edit(p,"native::Return(c, M2CullBoxAll(","native::Return(c, V40CullBoxAll(")
    # Recompile the selected chunks; no changes to guest precision or ordering.
    targets={"physxcore":("101180f0","10018570","10118ea0"),
             "all":("006128a0","006141c0","0169e610")}
    for module,addresses in targets.items():
        directory=root/"build/recomp"/module
        for header in ("v40_fp.h","v40_x87.h"):
            shutil.copyfile(HERE/header,directory/header)
        found=set()
        changed=0
        for f in directory.glob("part_*.c"):
            s=f.read_text()
            hits={a for a in addresses if re.search(r"\bvoid f_"+a+r"\(Ctx\* c\)\s*\{",s)}
            if not hits: continue
            found.update(hits)
            if not re.search(r"\bX87Compare(?:Status|FlagsL?)\(",s): continue
            anchor='#include "runtime_fp.h"'
            if s.count(anchor)!=1: raise RuntimeError(f"Unexpected includes: {f}")
            f.write_text(s.replace(anchor,anchor+'\n#include "v40_x87.h"'))
            changed+=1
        if module=="physxcore" and "101180f0" not in found:
            raise RuntimeError("Measured PhysX function is missing from generated source")
        print(f"V40 {module}: {changed} selected chunks; verified entries {sorted(found)}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
