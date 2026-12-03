#!/usr/bin/env python3
"""V79: bounded suffix probe and bulk fallback."""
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
    if "edge=end-1, span=1" not in target.read_text():
        raise RuntimeError("V79 expected V78 suffix search missing")
    shutil.copyfile(HERE/"v67_scan.hpp",target)
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V78 ReverseScan"
    if s.count(old)!=2:raise RuntimeError("V79 version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V79 BoundedScan"))
    print("V79: bounded suffix probe, bulk fallback and exact transfer rectangles")
