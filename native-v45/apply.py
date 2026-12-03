#!/usr/bin/env python3
"""V45: native FP rounding and exact extended-format conversion."""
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
def host(root):
    names=re.findall(r"^#define (\w+) V45_", (HERE/"v45_fp.h").read_text(), re.M)
    if len(names)!=8:raise RuntimeError("Unexpected V45 FP remaps")
    calls=re.compile(r"\b(?:"+"|".join(names)+r")\(")
    total=0
    for module in ("all","physxcore","nxcooking","apex_release","apex_clothing",
                   "apex_destructible","apex_emitter","apex_iofx","apex_particles"):
        directory=root/"build/recomp"/module
        shutil.copyfile(HERE/"v45_fp.h",directory/"v45_fp.h")
        changed=0
        for f in directory.glob("part_*.c"):
            s=f.read_text()
            if not calls.search(s):continue
            edit(f,'#include "runtime_fp.h"','#include "runtime_fp.h"\n#define M2V45_REMAP 1\n#include "v45_fp.h"')
            changed+=1
        total+=changed
        print(f"V45 {module}: {changed} native FP chunks")
    if not total:raise RuntimeError("No matching V45 FP calls")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V44 NativeVector","Mafia2 Vulkan V45 NativeFloat",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
