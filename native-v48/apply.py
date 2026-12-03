#!/usr/bin/env python3
"""V48: bounded GPU work reduction, exact texture transition preparation."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(path,old,new,n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool strictEarlyReadDepth = false;",
         "    bool strictEarlyReadDepth = false;\n    bool exactRepeatedClears = false;")
    p=root/"src/renderer.cpp"
    # This is independent of adjacent-draw merging, which remains disabled.
    # The existing lastClear state is reset at pass begin and after real
    # draws, and records the exact rectangle and all three aspect values.
    edit(p,'''    if (vk.options.batchAdjacentIndexedDraws && (prior.aspects & aspects) == aspects &&''',
         '''    if ((vk.options.exactRepeatedClears || vk.options.batchAdjacentIndexedDraws) &&
        (prior.aspects & aspects) == aspects &&''')
    # The V39 narrow gate is unchanged: no depth writes, query, stencil,
    # blend, alpha discard, coverage output or shader depth replacement.
    # Count the actual newly selected shader variants in existing telemetry.
    edit(p,'''    vk.counters.opaqueEarlyDepthDraws += earlyOpaque && shadeFragments;''',
         '''    vk.counters.opaqueEarlyDepthDraws += (earlyOpaque || strictEarly) && shadeFragments;''')
    # The original transition path resolves each image even if a shader
    # binds it to multiple samplers. Resolve through the existing exact
    # hot texture metadata cache; preserve validation before all barriers.
    edit(p,'''        entries[i] = &vk.textures.at(ids[i]);
        require(entries[i]->defined, "Texture sampling requires defined data");''',
         '''        entries[i] = vk.findHotTexture(ids[i]);
        require(entries[i] && entries[i]->defined, "Texture sampling requires defined data");''')
    p=root/"bridge.cpp"
    edit(p,'''            o.strictEarlyReadDepth = gameMarker("mafia2-vulkan-v39-early-read-depth.enable");''',
         '''            // Strict V39 read-only early depth; no broader V24 fast path.
            o.strictEarlyReadDepth =
                !gameMarker("mafia2-vulkan-v48-reference-depth.enable") &&
                (!gameMarker("mafia2-vulkan-v24-fast.enable") ||
                 gameMarker("mafia2-vulkan-v39-early-read-depth.enable"));
            o.exactRepeatedClears = !gameMarker("mafia2-vulkan-v48-reference-clears.enable");''')
    edit(p,'''                        sampledTargets[sampledCount++] = handle;''',
         '''                        // Same image can be read by several samplers. Its layout
                        // transition is needed once, not once per binding.
                        if (std::find(sampledTargets.begin(), sampledTargets.begin()+sampledCount,
                                      handle) == sampledTargets.begin()+sampledCount)
                            sampledTargets[sampledCount++] = handle;''')
    edit(p,"Mafia2 Vulkan V47 NativeBindings","Mafia2 Vulkan V48 NativeWork",2)
    p=root/"tests/smoke.cpp"
    edit(p,"void verifyPresentationGeometry() {",
         (HERE/"gpu_test.inc").read_text()+"\nvoid verifyPresentationGeometry() {")
    edit(p,"    verifyMaskedFragmentOmission(layout, options.validation);",
         "    verifyMaskedFragmentOmission(layout, options.validation);\n    verifyV48Work(layout, options.validation);")
    print("V48: strict read-only early depth, exact redundant clears, unique sampled targets")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
