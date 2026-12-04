#!/usr/bin/env python3
"""V142: verify exact coarse geometry path from V83 and update build identity."""
import argparse
from pathlib import Path
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    for proof in ("work::coarseSparseScan(end-first,largeSparse)",
                  "work::hierarchicalGeometry(old, incoming, first, end,",
                  "vk.options.sparseInteriorGeometry &&",
                  "work::likelySparseGeometry(old, incoming, first, end)"):
        if proof not in s:raise RuntimeError("V142 geometry proof missing: "+proof)
    p=root/"bridge.cpp"
    s=p.read_text()
    old="Mafia2 Vulkan V141 UniformNEON"
    if s.count(old)!=2:raise RuntimeError("V142 bridge version anchor")
    p.write_text(s.replace(old,"Mafia2 Vulkan V142 CrossPortGeometry"))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
