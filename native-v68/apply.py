#!/usr/bin/env python3
"""V68: use one tested row/column search for both texture rectangle formats."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    src=a.root/"src"
    shutil.copyfile(HERE/"v68_rect.hpp",src/"v68_rect.hpp")
    for name in ("v56_rect.hpp","v57_blocks.hpp"):
        if '#include "v68_rect.hpp"' not in (src/name).read_text():
            raise RuntimeError(f"V68 updated rectangle header missing: {name}")
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V67 ExactScan"
    if s.count(old)!=2:raise RuntimeError("V68 bridge version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V68 RowScan"))
    print("V68: exact dirty row and column search; shared 4/8/16-byte helper")
