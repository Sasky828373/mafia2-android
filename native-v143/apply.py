#!/usr/bin/env python3
"""V143: bounded mixed-pool descriptor retirement batching."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V143 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    for proof in ("if (descriptor.serial > completed)",
                  "retiredBatch.add(descriptor.poolIndex,descriptor,releaseRetired);",
                  "retiredBatch.flush(releaseRetired);",
                  "pageBatch.add(d.poolIndex,d,releasePageSets);",
                  "pageBatch.flush(releasePageSets);",
                  "require(pool.used.contains(released)",
                  "if(status==VK_SUCCESS)pool.used.remove(released);"):
        if proof not in s:raise RuntimeError("V143 lifetime/accounting proof missing: "+proof)
    # Both callbacks already operate on completed, independent descriptor
    # sets and pass the actual owner index to V115. No allocation, lifetime
    # predicate, descriptor reuse or GPU command ordering is modified.
    s=edit(s,"m2v114::DescriptorBatch<std::size_t,CachedDescriptor> retiredBatch;",
             "m2v143::PoolBatch<std::size_t,CachedDescriptor> retiredBatch;")
    s=edit(s,"m2v114::DescriptorBatch<std::size_t,CachedDescriptor> pageBatch;",
             "m2v143::PoolBatch<std::size_t,CachedDescriptor> pageBatch;")
    shutil.copyfile(HERE/"pool_batch.hpp",p.parent/"v143_pool_batch.hpp")
    p.write_text('#include "v143_pool_batch.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V142 CrossPortGeometry","Mafia2 Vulkan V143 PoolBatch",2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
