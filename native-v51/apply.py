#!/usr/bin/env python3
"""V51: exact small-copy fast paths and native lock-shadow metadata reuse."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/m2_imports.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v51_work.hpp")
    edit(p,'#include <mutex>','#include <mutex>\n#include "v51_work.hpp"')
    # V35 already split nonoverlapping copies from memmove.
    # Preserve that large-copy path; only use the new helper for small sizes.
    edit(p,'''        if (distance >= n) std::memcpy(d, s, n);
        else std::memmove(d, s, n);''','''        if (n <= 64) m2v51::move(d, s, n);
        else if (distance >= n) std::memcpy(d, s, n);
        else std::memmove(d, s, n);''')
    p=root/"src/native/d3d9.cpp"
    edit(p,'#include "v37_query_cache.hpp"','#include "v37_query_cache.hpp"\n#include "v51_work.hpp"')
    edit(p,'std::map<std::pair<void*, uint32_t>, Shadow> g_shadows;  // (object, subresource) -> shadow',
         '''std::map<std::pair<void*, uint32_t>, Shadow> g_shadows;  // (object, subresource) -> shadow
m2v51::ShadowHot<Shadow> g_shadow_hot;  // protected by the same g_mutex''')
    edit(p,'        Shadow& s = g_shadows[{object, sub}];',
         '        Shadow& s = *g_shadow_hot.get(g_shadows, object, sub, true);')
    edit(p,'''        auto it = g_shadows.find({object, sub});
        if (it == g_shadows.end() || !it->second.host) return;
        Shadow& s = it->second;''',
         '''        auto* hit = g_shadow_hot.get(g_shadows, object, sub, false);
        if (!hit || !hit->host) return;
        Shadow& s = *hit;''')
    edit(p,'''    for (auto it = g_shadows.lower_bound({object, 0}); it != g_shadows.end() && it->first.first == object;) {''',
         '''    g_shadow_hot.forget(object);
    for (auto it = g_shadows.lower_bound({object, 0}); it != g_shadows.end() && it->first.first == object;) {''')
    import re
    removals=re.findall(r"\bg_shadows\s*\.\s*(erase|clear|extract|swap)\s*\(",p.read_text())
    if removals!=["erase"]:
        raise RuntimeError(f"V51 unexpected shadow removal paths: {removals}")
    print("V51: native fixed-size memmove, exact shadow metadata cache with release invalidation")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V50 StreamingPaths","Mafia2 Vulkan V51 NativeCopies",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
