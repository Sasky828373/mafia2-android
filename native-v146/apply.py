#!/usr/bin/env python3
"""V146: BO2 read-only blended early depth candidate; preserve lighting."""
import argparse
from pathlib import Path
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V146 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    r=p.read_text()
    for proof in ("strictEarlyEligible && !depthWrite && state.blend;",
                  "!vk.queryActive &&", "!state.stencilTest &&",
                  "state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage()"):
        if proof not in r:raise RuntimeError("V146 missing V58 proof: "+proof)
    p=root/"bridge.cpp"
    s=p.read_text()
    s=edit(s,'''            o.earlyBlendedReadDepth = o.strictEarlyReadDepth &&
                gameMarker("mafia2-vulkan-v58-experimental-blend.enable") &&
                !gameMarker("mafia2-vulkan-v58-reference-blend.enable");''',
        '''            o.earlyBlendedReadDepth = o.strictEarlyReadDepth &&
                (gameMarker("mafia2-vulkan-v58-experimental-blend.enable") ||
                 m2v144::candidate(true,gameMarker("mafia2-gfx-reference.enable"),
                    gameMarker("mafia2-v144-baseline.enable"),
                    gameMarker("mafia2-v146-no-early-blend.enable"))) &&
                !gameMarker("mafia2-vulkan-v58-reference-blend.enable");''')
    p.write_text(edit(s,"Mafia2 Vulkan V145 DrawWork","Mafia2 Vulkan V146 HostPGO",2))
    t=(root/"tests/smoke.cpp").read_text()
    if "verifyV58Blend(layout,options.validation);" not in t:
        raise RuntimeError("V146 existing V58 actual image regression missing")
    print("V146: narrow read-only blended early-depth candidate, preserves original lighting and V58 guards")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
