#!/usr/bin/env python3
"""V148: exact early rejection at bridge; V59 guarded opaque early-depth trial."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V148 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"bridge.cpp"
    s=p.read_text()
    a=s.index("// Test cheap rejection candidates before touching attachment metadata.")
    b=s.index("resolvePassBindings();",a)
    block=s[a:b]
    for proof in ("const bool ready = samePass ||",
                  "(!depth.p || !depthUsed() || surf(depth.p)->hasContents())",
                  "const bool opaqueAlphaOnly =",
                  "writtenDepthAspects() != 0"):
        if proof not in block:raise RuntimeError("V148 bridge proof missing: "+proof)
    block=edit(block,"if (workReduction && !coverage && !clears && !pendingBackCopy.p)",
        """if ((workReduction || exactNoOutputV148) && !coverage && !clears && !pendingBackCopy.p)""")
    block=edit(block,"if (alphaNever || depthNever || noColor || opaqueAlphaOnly || outside) {",
        """const bool rejectEarlyV148 = m2v148::candidate(exactNoOutputV148,
                noColor,opaqueAlphaOnly,writtenDepthAspects() != 0);
            if (rejectEarlyV148 ||
                (workReduction && (alphaNever || depthNever || noColor || opaqueAlphaOnly || outside))) {""")
    block=edit(block,"if (ready && (alphaNever || realDepth || noColor || opaqueAlphaOnly || exactRasterExtent)) {",
        """if (ready && (rejectEarlyV148 ||
                    (workReduction && (alphaNever || realDepth || noColor || opaqueAlphaOnly || exactRasterExtent)))) {""")
    s=s[:a]+block+s[b:]
    # gameMarker is Android-only; cache this once during device option
    # initialization, not inside the hot draw method. Host keeps baseline.
    s=edit(s,"    bool exactTileStores = false;",
             "    bool exactTileStores = false;\n    bool exactNoOutputV148 = false;")
    s=edit(s,"            o.flushOcclusionQueries=v94Submit.queryFlush;",
        """            o.flushOcclusionQueries=v94Submit.queryFlush;
            exactNoOutputV148 = !gameMarker("mafia2-gfx-reference.enable") &&
                !gameMarker("mafia2-v144-baseline.enable") &&
                !gameMarker("mafia2-v148-no-early-reject.enable");""")
    s=edit(s,'''            o.earlyOpaqueWriteDepth = o.strictEarlyReadDepth &&
                gameMarker("mafia2-vulkan-v59-experimental-write-depth.enable") &&
                !gameMarker("mafia2-vulkan-v59-reference-write-depth.enable");''',
        '''            o.earlyOpaqueWriteDepth = o.strictEarlyReadDepth &&
                (gameMarker("mafia2-vulkan-v59-experimental-write-depth.enable") ||
                 (!gameMarker("mafia2-gfx-reference.enable") &&
                  !gameMarker("mafia2-v144-baseline.enable") &&
                  gameMarker("mafia2-v148-opaque-early-depth.enable"))) &&
                !gameMarker("mafia2-vulkan-v59-reference-write-depth.enable");''')
    r=(root/"src/renderer.cpp").read_text()
    for proof in ("strictEarlyEligible && depthWrite && !state.blend;",
                  "state.alphaCompare == VK_COMPARE_OP_ALWAYS && !pixel.affectsDepthOrCoverage()",
                  "// Translated D3D9 shaders have no storage or atomic writes."):
        if proof not in r:raise RuntimeError("V148 backend proof missing: "+proof)
    if "verifyV59WriteDepth(layout,options.validation);" not in (root/"tests/smoke.cpp").read_text():
        raise RuntimeError("V148 existing depth-writing pixel regression missing")
    shutil.copyfile(HERE/"policy.hpp",root/"src/v148_policy.hpp")
    p.write_text('#include "src/v148_policy.hpp"\n'+edit(s,"Mafia2 Vulkan V147 EarlyZ","Mafia2 Vulkan V148 DrawReject",2))
    print("V148: exact output-free bridge rejection; independent opaque early depth trial")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
