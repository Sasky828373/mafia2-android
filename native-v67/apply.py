#!/usr/bin/env python3
"""V67: exact bounded byte comparisons for existing partial texture uploads."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def renderer(root):
    p=root/"src"
    shutil.copyfile(HERE/"v67_scan.hpp",p/"v67_scan.hpp")
    for name in ("v56_rect.hpp","v57_blocks.hpp"):
        if '#include "v67_scan.hpp"' not in (p/name).read_text():
            raise RuntimeError(f"V67 updated rectangle header missing: {name}")
    bridge=root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V66 MaterialCache"
    if s.count(old)!=2:raise RuntimeError("V67 bridge version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V67 ExactScan"))
    print("V67: exact prefix/suffix search for 4/8/16-byte units, same GPU upload rectangles")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
