#!/usr/bin/env python3
"""V92 preserve unchanged margins on dense uniform delta fallback."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/v37_uniform_delta.hpp"
    shutil.copyfile(HERE/"dense_range.hpp",p.parent/"v92_dense_range.hpp")
    edit(p,'#include "v80_register_mask.hpp"','#include "v80_register_mask.hpp"\n#include "v92_dense_range.hpp"')
    edit(p,'''    const auto fullCopy = [&] {
        std::memcpy(gpu, next, bytes);
        std::memcpy(shadow, next, bytes);
        return bytes;
    };''','''    const auto denseCopy = [&](std::size_t first) {
        return uploadDenseRangeV92(gpu,shadow,next,bytes,count ? ranges[0].first : first);
    };''')
    edit(p,"return fullCopy();","return denseCopy(first);",2)
    edit(root/"bridge.cpp","Mafia2 Vulkan V91 ShadowWork","Mafia2 Vulkan V92 UniformBandwidth",2)
    print("V92: exact unchanged margins excluded from dense uniform fallback")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
