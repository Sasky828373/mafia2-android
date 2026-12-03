#!/usr/bin/env python3
"""V61: exact scene-octree traversal with no useless empty-child lookup."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new):
    if s.count(old)!=1:
        raise RuntimeError(f"V61 expected one anchor, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize(s):
    s=edit(s,'''        if (!e.level) continue;
        const uint32_t table = R32(levels + 4u * e.level - 4);
        const uint32_t mask = R32(table + 0x24), buckets = R32(table + 0x18);
        uint32_t children = R16(node + 0x30) & 0xff;''','''        if (!e.level) continue;
        uint32_t children = R16(node + 0x30) & 0xff;
        // A sparse internal node can have objects but no children.
        // Object callbacks above still run in exactly the original order.
        if (!children) continue;
        const uint32_t table = R32(levels + 4u * e.level - 4);
        const uint32_t mask = R32(table + 0x24), buckets = R32(table + 0x18);''')
    s=edit(s,'''        uint32_t kids[8], k = 0;
        const uint32_t base = m2v46::childBase(x, y, z);''','''        const uint32_t base = m2v46::childBase(x, y, z);
        const auto childLevel = uint8_t(e.level - 1);''')
    s=edit(s,'''            kids[k++] = p;
        }
        for (uint32_t i = 0; i < k; ++i)
            if (n < 0x80) st[n++] = {kids[i], uint8_t(e.level - 1)};''','''            // Children are still resolved in ascending bit order, then
            // visited in reverse via LIFO. Preserve the 128-entry limit
            // and all occupied-child hash lookups, even when full.
            if (n < 0x80) st[n++] = {p, childLevel};
        }''')
    return s
def host(root,test_dir):
    p=root/"src/native/m2_octree.h"
    old=p.read_text()
    new=optimize(old)
    if test_dir:
        test_dir.mkdir(parents=True,exist_ok=True)
        (test_dir/"reference.hpp").write_text(old.replace("namespace m2oct", "namespace m2oct_reference"))
        (test_dir/"optimized.hpp").write_text(new)
        shutil.copyfile(p.parent/"v46_work.hpp",test_dir/"v46_work.hpp")
        for name in ("guest.h","test.cpp"):
            shutil.copyfile(HERE/name,test_dir/name)
    p.write_text(new)
    print("V61: sparse scene traversal skips empty child tables and intermediate stack copies")
def renderer(root):
    p=root/"bridge.cpp"
    s=p.read_text()
    old="Mafia2 Vulkan V60 SDSWork"
    if s.count(old)!=2:raise RuntimeError("V61 bridge version anchors")
    p.write_text(s.replace(old,"Mafia2 Vulkan V61 SceneTraversal"))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    p.add_argument("--test-dir",type=Path)
    a=p.parse_args()
    if a.component=="host":host(a.root,a.test_dir)
    else:renderer(a.root)
