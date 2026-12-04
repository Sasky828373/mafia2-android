#!/usr/bin/env python3
"""V130: move query ownership into the frame without extra atomic operations."""
import argparse
from pathlib import Path
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V130 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    a=s.index("void Renderer::Impl::activateCoverage()")
    b=s.index("void Renderer::beginOcclusion(",a)
    block=s[a:b]
    block=edit(block,"    const auto& result = deferredCoverage;\n","")
    before=block[:block.index("    frame.queries.push_back(result);")]
    if "result" in before:raise RuntimeError("V130 result used before ownership transfer")
    block=edit(block,"    frame.queries.push_back(result);",
               """    // Transfer existing ownership directly rather than incrementing
    // and decrementing the shared reference count on every query.
    frame.queries.push_back(std::move(deferredCoverage));
    const auto& result = frame.queries.back();""")
    block=edit(block,"    deferredCoverage.reset();\n","")
    s=s[:a]+block+s[b:]
    p.write_text(s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V129 EarlyNoOutput","Mafia2 Vulkan V130 QueryOwnership",2))
    print("V130: move query ownership to frame, no extra atomic refcount roundtrip")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
