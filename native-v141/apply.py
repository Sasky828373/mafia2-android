#!/usr/bin/env python3
"""V141: native exact four-register bool packing and compare."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def renderer(root):
    p=root/"src/v131_uniform_plan.hpp"
    if 'm2v141::normalize<Compare>' not in p.read_text():
        raise RuntimeError("V141 uniform-plan integration missing")
    p=root/"bridge.cpp"
    s=p.read_text()
    old="Mafia2 Vulkan V140 PassProof"
    if s.count(old)!=2:raise RuntimeError("V141 bridge version anchor")
    p.write_text(s.replace(old,"Mafia2 Vulkan V141 UniformNEON"))
    # V131 copies its plan into src/ before this step.
    shutil.copyfile(HERE/"v141_bool_pack.hpp",root/"src/v141_bool_pack.hpp")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
