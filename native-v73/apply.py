#!/usr/bin/env python3
"""V73 skip groups of unchanged shader constants using exact comparisons."""
import argparse
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    h=a.root/"src/v37_uniform_delta.hpp"
    if "line += 192;" not in h.read_text():
        raise RuntimeError("V73 updated uniform helper missing")
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V72 PartialRecovery"
    if s.count(old)!=2:raise RuntimeError("V73 version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V73 UniformGroups"))
    print("V73: exact 256-byte unchanged uniform group skip, unchanged write policy")
