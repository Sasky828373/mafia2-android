#!/usr/bin/env python3
"""V74 validated additional periodic DEFLATE paths in the V62 helper."""
import argparse
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    if "repeat48(out,distance,length)" not in (a.root/"tests/v35_inflate.hpp").read_text():
        raise RuntimeError("V74 decoder test integration missing")
    if "inline bool repeat48(" not in (a.root/"tests/v62_match.hpp").read_text():
        raise RuntimeError("V74 helper missing")
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V73 UniformGroups"
    if s.count(old)!=2:raise RuntimeError("V74 version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V74 StreamPatterns"))
    print("V74: extra exact 48-byte periodic match stores; original decoder fallback retained")
