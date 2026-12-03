#!/usr/bin/env python3
"""V80: compare shader registers using paired 64-bit NEON lanes."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    target=a.root/"src/v37_uniform_delta.hpp"
    s=target.read_text()
    start=s.index("inline unsigned dirtyRegisters64(")
    end=s.index("inline std::size_t uploadRegisterDeltaV37(",start)
    if "vminvq_u8" not in s[start:end] or "line += 192;" not in s:
        raise RuntimeError("V80 expected V73 uniform delta implementation missing")
    s=s[:start]+"""inline unsigned dirtyRegisters64(const std::uint8_t* a,const std::uint8_t* b) {
    return dirtyRegistersV80(a,b);
}

"""+s[end:]
    anchor="namespace m2vk::work {"
    if s.count(anchor)!=1:
        raise RuntimeError("V80 uniform namespace anchor")
    target.write_text(s.replace(anchor,'#include "v80_register_mask.hpp"\n\n'+anchor))
    shutil.copyfile(HERE/"register_mask.hpp",target.parent/"v80_register_mask.hpp")
    bridge=a.root/"bridge.cpp"
    s=bridge.read_text()
    old="Mafia2 Vulkan V79 BoundedScan"
    if s.count(old)!=2:raise RuntimeError("V80 version anchors")
    bridge.write_text(s.replace(old,"Mafia2 Vulkan V80 RegisterPairs"))
    print("V80: exact NEON register mask; unchanged dirty ranges and GPU uploads")
