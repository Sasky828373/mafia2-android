#!/usr/bin/env python3
"""V77: bound texture updates by checking changed edge rows first."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    target=a.root/"src/v68_rect.hpp"
    if "for(auto y=top;y<bottom&&(left||right<cols);++y)" not in target.read_text():
        raise RuntimeError("V77 expected V68 row scan missing")
    shutil.copyfile(HERE/"v68_rect.hpp",target)
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V76 ClearRegions"
    if s.count(old)!=2:raise RuntimeError("V77 bridge version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V77 TextureScan"))
    print("V77: exact edge-first changed rectangle search; identical transfer bounds")
