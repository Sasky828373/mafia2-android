#!/usr/bin/env python3
"""V147: enable proven read-only Early-Z for the experimental full-quality profile."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent

def edit(s,a,b,n=1):
    if s.count(a)!=n:
        raise RuntimeError(f"V147 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)

def renderer(root):
    p=root/"src/renderer.cpp"
    r=p.read_text()
    for proof in (
        "const bool strictEarlyEligible =",
        "!vk.queryActive &&",
        "!state.stencilTest",
        "state.depthTest",
        "state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage()",
        "strictEarlyEligible && !depthWrite && state.blend;",
    ):
        if proof not in r:
            raise RuntimeError("V147 depth/coverage safety proof missing: "+proof)
    t=(root/"tests/smoke.cpp").read_text()
    for name in ("verifyV48Work", "verifyV58Blend", "verifyV59WriteDepth"):
        if name+"(" not in t:
            raise RuntimeError("V147 GPU regression absent: "+name)
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in (
        "o.strictEarlyReadDepth=false;",
        "m2v144::candidate(true,gameMarker",
        "mafia2-v146-no-early-blend.enable",
        "Mafia2 Vulkan V146 HostPGO",
    ):
        if proof not in s:
            raise RuntimeError("V147 bridge reference or rollback proof missing: "+proof)
    # V48, not V39, owns the effective cumulative assignment.
    # Normal V48 already enables strict read-only Early-Z. Preserve that
    # behavior, including the legacy/reference overrides, and add A/B veto.
    s=edit(s,
        '''o.strictEarlyReadDepth =
                !gameMarker("mafia2-vulkan-v48-reference-depth.enable") &&
                (!gameMarker("mafia2-vulkan-v24-fast.enable") ||
                 gameMarker("mafia2-vulkan-v39-early-read-depth.enable"));''',
        '''o.strictEarlyReadDepth =
                !gameMarker("mafia2-v147-no-read-depth.enable") &&
                !gameMarker("mafia2-vulkan-v48-reference-depth.enable") &&
                (!gameMarker("mafia2-vulkan-v24-fast.enable") ||
                 gameMarker("mafia2-vulkan-v39-early-read-depth.enable"));''')
    s=edit(s,"Mafia2 Vulkan V146 HostPGO","Mafia2 Vulkan V147 EarlyZ",2)
    shutil.copyfile(HERE/"policy.hpp",root/"src/v147_policy.hpp")
    p.write_text('#include "src/v147_policy.hpp"\n'+s)
    print("V147: V48 read-only Early-Z preserved with independent A/B veto")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
