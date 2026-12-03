#!/usr/bin/env python3
"""V63 cull math lives in the V40 header used by both production and tests."""
import argparse
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    f=a.root/"bridge.cpp"
    s=f.read_text()
    old="Mafia2 Vulkan V62 NativeRepeat"
    if s.count(old)!=2:raise RuntimeError("V63 bridge version anchors")
    f.write_text(s.replace(old,"Mafia2 Vulkan V63 CullWork"))
