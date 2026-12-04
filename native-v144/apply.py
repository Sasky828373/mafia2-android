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
    p=root/"src/renderer.cpp"
    s=p.read_text()
    for proof in ("optimizer.RegisterPerformancePasses(true);",
                  "spvOptimizerOptionsSetPreserveBindings(opts,true);",
                  "spvOptimizerOptionsSetPreserveSpecConstants(opts,true);",
                  "optimizedSuccessfully=validator.Validate(words);"):
        if proof not in s:raise RuntimeError("V144 shader proof missing: "+proof)
    s=edit(s,'marker("mafia2-vulkan-v93-performance-passes.enable"));',
        '''m2v144::performanceShader(true,marker("mafia2-gfx-reference.enable"),
                    marker("mafia2-v144-baseline.enable"),
                    marker("mafia2-v144-no-shader.enable"),
                    marker("mafia2-vulkan-v84-performance-shaders.enable"),
                    marker("mafia2-vulkan-v93-performance-passes.enable")));''')
    p.write_text('#include "v144_policy.hpp"\n'+s)
    shutil.copyfile(HERE/"policy.hpp",root/"src/v144_policy.hpp")
    print("V144: candidate shader recipe, exact depth vertex, adjacent draw batching, 512 submit threshold; explicit baseline")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
