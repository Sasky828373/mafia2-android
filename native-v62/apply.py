#!/usr/bin/env python3
"""V62 exact periodic DEFLATE matches; retain all bounds and fallback semantics."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def decoder(p):
    shutil.copyfile(HERE/"match.hpp",p.parent/"v62_match.hpp")
    edit(p,"#include <cstring>","#include <cstring>\n#include \"v62_match.hpp\"")
    edit(p,'''    if (distance == 2 || distance == 4 || distance == 8) {''',
         '''    if (m2v62::repeat32(out,distance,length)) return;
    if (m2v62::repeat48(out,distance,length)) return;
    if (distance == 2 || distance == 4 || distance == 8) {''')
def renderer(root):
    decoder(root/"tests/v35_inflate.hpp")
    edit(root/"bridge.cpp","Mafia2 Vulkan V61 SceneTraversal","Mafia2 Vulkan V62 NativeRepeat",2)
def host(root):
    decoder(root/"src/native/m2_inflate35.h")
    print("V62: exact 32-byte periodic NEON stores for long validated DEFLATE matches")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
