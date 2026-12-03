#!/usr/bin/env python3
"""V78: exact backward texture scan with disjoint comparison blocks."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    target=a.root/"src/v67_scan.hpp"
    if "end-begin-1" not in target.read_text():
        raise RuntimeError("V78 expected V67 suffix search missing")
    shutil.copyfile(HERE/"v67_scan.hpp",target)
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V77 TextureScan"
    if s.count(old)!=2:raise RuntimeError("V78 version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V78 ReverseScan"))
    print("V78: exact suffix search with nonoverlapping blocks")
