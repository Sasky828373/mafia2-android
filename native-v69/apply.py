#!/usr/bin/env python3
"""V69 exact mip shadow: bounded two-way replacement and GPU regression."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/v55_mip_rows.hpp"
    if "Buckets=8" not in p.read_text():
        raise RuntimeError("V69 updated shadow header missing")
    edit(root/"bridge.cpp","Mafia2 Vulkan V68 RowScan","Mafia2 Vulkan V69 ResidentMips",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",(HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyV65Subcopy(options.validation);","    verifyV65Subcopy(options.validation);\n    verifyV69ResidentMips(options.validation);")
    print("V69: exact 16-slot two-way mip shadow; Vulkan collision regression")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
