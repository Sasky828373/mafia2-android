#!/usr/bin/env python3
"""V113 version label; host keyboard implementation is tracked source."""
import argparse
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    f=a.root/"bridge.cpp"
    s=f.read_text()
    old="Mafia2 Vulkan V112 WorkAudit"
    if s.count(old)!=2:raise RuntimeError("V113 version anchors")
    f.write_text(s.replace(old,"Mafia2 Vulkan V113 SourceAudit"))
