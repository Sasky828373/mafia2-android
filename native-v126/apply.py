#!/usr/bin/env python3
"""V126: independent preserved depth/stencil stores in writable layout."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V126 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    r=p.read_text()
    for proof in ("if (pass.readOnlyDepth || pass.skipDepthStore)",
                  "stencil.storeOp = pass.readOnlyDepth || pass.skipStencilStore",
                  "A draw cannot write a depth attachment whose stores are omitted",
                  "A draw cannot write a stencil attachment whose stores are omitted",
                  "A clear cannot write depth whose stores are omitted",
                  "A clear cannot write stencil whose stores are omitted"):
        if proof not in r:
            raise RuntimeError("V126 missing backend aspect safety guard: "+proof)
    p=root/"bridge.cpp"
    s=p.read_text()
    for proof in ("passOmittedStores & aspectsWritten()", "reopenForDepthWrite();",
                  "passOmittedStores = (p.readOnlyDepth || p.skipDepthStore ? D3DCLEAR_ZBUFFER : 0)",
                  "(p.readOnlyDepth || p.skipStencilStore ? D3DCLEAR_STENCIL : 0)"):
        if proof not in s:
            raise RuntimeError("V126 missing bridge reopen guard: "+proof)
    s=edit(s,'''                if (exactTileStores && !useReadOnlyDepth &&
                    m2vk::work::storeFreePass(forDraw, flags != 0, bool(coverage),
                        p.keepDepth && (!packedStencil || p.keepStencil),
                        writtenAspects != 0, retryReady(retry), !p.backbuffer)) {
                    // Keep the original ATTACHMENT layout, and retain every
                    // depth/stencil aspect. STORE_OP_NONE is core in Vulkan 1.3.
                    p.skipDepthStore = true;
                    p.skipStencilStore = packedStencil && p.withStencil;
                }''','''                if (exactTileStores && !useReadOnlyDepth) {
                    const bool eligible = m2vk::work::storeFreePass(forDraw, flags != 0,
                        bool(coverage), p.keepDepth && (!packedStencil || p.keepStencil),
                        false, retryReady(retry), !p.backbuffer);
                    // Preserve writable layout and all attachment aspects.
                    // V126 only extends V33 for independently unchanged
                    // packed aspects; a later writer still reopens the pass.
                    const bool mixed = writtenAspects != 0;
                    const bool allowMixed = !gameMarker("mafia2-vulkan-v126-reference-aspects.enable");
                    const auto stores = m2v126::select(eligible && (!mixed || allowMixed),
                        packedStencil,p.withStencil,p.keepDepth,p.keepStencil,
                        bool(writtenAspects & D3DCLEAR_ZBUFFER),
                        bool(writtenAspects & D3DCLEAR_STENCIL));
                    p.skipDepthStore = stores.depth;
                    p.skipStencilStore = stores.stencil;
                }''')
    # Resolve the reference marker only once, not once per pass.
    s=edit(s,'''                    const bool allowMixed = !gameMarker("mafia2-vulkan-v126-reference-aspects.enable");''',
           '''#if defined(__ANDROID__)
                    static const bool allowMixed = !gameMarker("mafia2-vulkan-v126-reference-aspects.enable");
#else
                    constexpr bool allowMixed = true;
#endif''')
    shutil.copyfile(HERE/"aspect_store.hpp",root/"src/v126_aspect_store.hpp")
    p.write_text('#include "src/v126_aspect_store.hpp"\n'+edit(s,"Mafia2 Vulkan V125 CanonicalBlend","Mafia2 Vulkan V126 AspectStores",2))
    t=(root/"tests/smoke.cpp").read_text()
    if "verifySeparateAspectStores(layout, options.validation);" not in t:
        raise RuntimeError("V126 requires existing real separate-aspect GPU regression")
    print("V126: independent unchanged depth/stencil store omission; preserve layout, clear/query/retry and later writer guards")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
