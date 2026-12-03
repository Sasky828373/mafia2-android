#!/usr/bin/env python3
"""V82: bounded prefix probe complements V79 suffix scanning."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def renderer(root):
    p=root/"src/v67_scan.hpp"
    s=p.read_text()
    start=s.index("inline std::size_t firstChangedUnit(")
    end=s.index("inline std::size_t lastChangedUnit(",start)
    if "Probe at most 64 bytes near the end" not in s or "(end-1)*bytes" not in s[start:end]:
        raise RuntimeError("V82 expected V79 exact scanner missing")
    replacement="""inline std::size_t firstChangedUnit(const unsigned char* a,const unsigned char* b,
                                    std::size_t end,std::size_t bytes) {
    return firstChangedUnitV82(a,b,end,bytes);
}
"""
    s=s[:start]+replacement+s[end:]
    if s.count('#include <cstring>')!=1:
        raise RuntimeError("V82 header anchor missing")
    p.write_text(s.replace('#include <cstring>','#include <cstring>\n#include "v82_prefix.hpp"'))
    shutil.copyfile(HERE/"prefix.hpp",p.parent/"v82_prefix.hpp")
    bridge=root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V81 HotRegions"
    if s.count(old)!=2:raise RuntimeError("V82 bridge version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V82 EdgeProbe"))
    print("V82: bounded exact prefix probe; existing suffix and upload bounds unchanged")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
