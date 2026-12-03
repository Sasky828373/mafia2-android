#!/usr/bin/env python3
"""V46: exact native allocator class and octree hash work reduction."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(path,old,new,n=1):
    s=path.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{path}: expected {n}, found {s.count(old)}: {old[:120]}")
    path.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/memory.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v46_work.hpp")
    edit(p,'#include "guest.h"','#include "guest.h"\n#include "v46_work.hpp"')
    edit(p,'''uint32_t RoundUp(uint32_t v, uint32_t a) { return (v + a - 1) & ~(a - 1); }''','''// V46: checked page-size rounding in v46_work.hpp.''')
    edit(p,'''    size = RoundUp(size ? size : 1, kPage);''','''    if (!m2v46::roundPages(size, kPage, size)) return 0;''')
    edit(p,'''int ClassFor(uint32_t total) {
    for (int i = 0; i < kClasses; ++i) {
        if (g_class_size[i] != 0xffffffffu && total <= g_class_size[i]) return i;
    }
    return -1;
}''','''int ClassFor(uint32_t total) {
    return m2v46::sizeClass(g_class_size, kClasses, total);
}''')
    edit(p,'''uint32_t HeapAlloc(uint32_t size) {
    std::lock_guard<std::mutex> lock(g_mutex);
    uint32_t total = size + sizeof(Header);''','''uint32_t HeapAlloc(uint32_t size) {
    if (size > UINT32_MAX - sizeof(Header)) return 0;
    const uint32_t total = size + sizeof(Header);
    const int cls = ClassFor(total);
    std::lock_guard<std::mutex> lock(g_mutex);''')
    edit(p,'''    int cls = ClassFor(total);
    uint32_t block;''','''    uint32_t block;''')
    edit(p,'''    if (h->cls != kLarge && size + sizeof(Header) <= g_class_size[h->cls]) {''','''    if (h->magic != kMagic || (h->cls != kLarge && h->cls >= uint32_t(kClasses)))
        return 0;
    if (size > UINT32_MAX - sizeof(Header)) return 0;
    if (h->cls != kLarge && size + sizeof(Header) <= g_class_size[h->cls]) {''')
    edit(p,'''    uint32_t a = HeapAlloc(n);
    memcpy(Ptr<void>(a), s, n);''','''    uint32_t a = HeapAlloc(n);
    if (!a) return 0;
    memcpy(Ptr<void>(a), s, n);''')
    p=root/"src/native/m2_octree.h"
    edit(p,'#include "guest.h"','#include "guest.h"\n#include "v46_work.hpp"')
    edit(p,'''        const uint32_t children = R16(node + 0x30) & 0xff;''','''        uint32_t children = R16(node + 0x30) & 0xff;''')
    edit(p,'''        for (uint32_t b = 0; b < 8; ++b) {
            if (!(children >> b & 1)) continue;
            const uint32_t cx = 2 * x + (b & 1), cy = 2 * y + (b >> 1 & 1), cz = 2 * z + (b >> 2);
            uint32_t p = R32(buckets + 4 * ((cz * 0x4f9ffb7u + cx * 0x466f45du + cy * 0x127409fu) & mask));''',
         '''        const uint32_t base = m2v46::childBase(x, y, z);
        while (children) {
            const unsigned b = m2v46::takeChild(children);
            const uint32_t cx = 2 * x + (b & 1), cy = 2 * y + (b >> 1 & 1), cz = 2 * z + (b >> 2);
            uint32_t p = R32(buckets + 4 * ((base + m2v46::childOffsets[b]) & mask));''')
    print("V46: native size class selection, checked page rounding, sparse child iteration")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V45 NativeFloat","Mafia2 Vulkan V46 NativeHeap",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
