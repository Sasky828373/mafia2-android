#!/usr/bin/env python3
"""V144 HighImpact candidate: promote isolated full-quality GPU/CPU experiments."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V144 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in ("o.batchAdjacentIndexedDraws=false;",
                  "o.specializeDepthVertexShaders=false;",
                  "o.earlyOpaqueWriteDepth=false;",
                  "o.discardFullOverwrite=false;",
                  "o.flushOcclusionQueries=v94Submit.queryFlush;"):
        if proof not in s:raise RuntimeError("V144 safety proof missing: "+proof)
    # The existing Android nonlegacy block retains all original eligibility
    # checks inside Renderer. Never default-enable overwrite, early writes,
    # writable-depth changes, UBWC, GMEM, reduced shadows or approximate queries.
    s=edit(s,'gameMarker("mafia2-vulkan-v108-batch.enable"),',
        '''m2v144::batch(true,gameMarker("mafia2-gfx-reference.enable"),
                        gameMarker("mafia2-v144-baseline.enable"),
                        gameMarker("mafia2-v144-no-batch.enable"),
                        gameMarker("mafia2-vulkan-v108-batch.enable"),
                        gameMarker("mafia2-vulkan-v108-overwrite.enable")),''')
    s=edit(s,'gameMarker("mafia2-vulkan-v89-depth-vertex.enable");',
        '''gameMarker("mafia2-vulkan-v89-depth-vertex.enable") ||
                    m2v144::candidate(true,gameMarker("mafia2-gfx-reference.enable"),
                        gameMarker("mafia2-v144-baseline.enable"),
                        gameMarker("mafia2-v144-no-depth-vertex.enable"));''')
    s=edit(s,'gameMarker("mafia2-vulkan-v94-batch512.enable"));',
        '''gameMarker("mafia2-vulkan-v94-batch512.enable") ||
                m2v144::candidate(true,gameMarker("mafia2-gfx-reference.enable"),
                    gameMarker("mafia2-v144-baseline.enable"),
                    gameMarker("mafia2-v144-no-submit.enable")));''')
    s=edit(s,"Mafia2 Vulkan V143 PoolBatch","Mafia2 Vulkan V144 HighImpact",2)
    p.write_text('#include "src/v144_policy.hpp"\n'+s)
    # V106 deliberately removed the duplicated optimizer recipe from V93.
    # Do NOT re-register it or default to relaxed shader-size admission.
    # Keep the original validated shader path and explicit V93/V84 markers.
    s=(root/"src/renderer.cpp").read_text()
    for proof in ("optimizer.RegisterPerformancePasses(true);",
                  "marker(\"mafia2-vulkan-v93-performance-passes.enable\")",
                  "Accepted candidates still pass the original validation below."):
        if proof not in s:raise RuntimeError("V144 cumulative shader proof missing: "+proof)
    shutil.copyfile(HERE/"policy.hpp",root/"src/v144_policy.hpp")
    print("V144: original single shader recipe, exact depth vertex, adjacent draw batching, 512 submit threshold; explicit baseline")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
