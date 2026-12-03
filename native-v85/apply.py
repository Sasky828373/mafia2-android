#!/usr/bin/env python3
"""V85: skip known-full handle blocks; optional large dynamic GPU spares."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def host(root):
    p=root/"src/native/kernel32.cpp"
    s=p.read_text()
    # Do not enable the summary unless every handle table access can be
    # audited. An unrecognized alias or mutation keeps the existing path.
    stripped=re.sub(r'//[^\n]*|/\*[\s\S]*?\*/','',s)
    accesses=re.findall(r'\bg_handles\b[^\n]*',stripped)
    allowed=r'g_handles\s*\[[^\]\n]+\]\s*\.\s*(?:load|store|exchange)\s*\('
    declaration=r'g_handles\s*\[[^\]\n]+\]\s*(?:\{\s*\})?\s*;'
    unknown=[x for x in accesses if not re.match(allowed,x) and not re.fullmatch(declaration,x.strip())]
    writes=re.findall(r'\bg_handles\s*\[[^\]\n]+\]\s*\.\s*(store|exchange)\s*\(',stripped)
    old_scan="""    uint32_t i = g_first_free_handle;
    while (i < g_handles_used && g_handles[i].load(std::memory_order_relaxed)) ++i;"""
    old_close="""        obj = g_handles[i].exchange(nullptr);
        if (obj) g_first_free_handle = std::min(g_first_free_handle, i);"""
    cursor="uint32_t g_first_free_handle = 0;  // guarded by g_handles_mutex"
    include="#include <array>"
    if unknown or sorted(writes)!=["exchange","store"] or any(s.count(x)!=1 for x in (old_scan,old_close,cursor,include)):
        print("V85 host: handle mutation audit not satisfied; preserving original allocator")
        return
    shutil.copyfile(HERE/"handle_scan.hpp",p.parent/"v85_handle_scan.hpp")
    s=s.replace(include,include+'\n#include "v85_handle_scan.hpp"')
    s=s.replace(cursor,cursor+"\nm2v85::FullHandleBlocks g_full_handle_blocks;")
    s=s.replace(old_scan,"""    uint32_t i = g_full_handle_blocks.find(g_first_free_handle,g_handles_used,
        [](uint32_t index) { return g_handles[index].load(std::memory_order_relaxed)!=nullptr; });""")
    s=s.replace(old_close,"""        obj = g_handles[i].exchange(nullptr);
        if (obj) {
            g_full_handle_blocks.invalidate(i);
            g_first_free_handle = std::min(g_first_free_handle, i);
        }""")
    p.write_text(s)
    print("V85 host: exact known-full handle block summary, original mutex retained")
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"handle_scan.hpp",p.parent/"v85_handle_scan.hpp")
    edit(p,'#include "v83_geometry.hpp"','#include "v83_geometry.hpp"\n#include "v85_handle_scan.hpp"')
    edit(p,'''        const bool usefulDynamicSpare = dynamic && data.size >= 4096 &&
            data.size <= 1024 * 1024 && edits->bytes() <= data.size / 4;''','''        const bool usefulDynamicSpare = dynamic && data.size >= 4096 &&
            ((data.size <= 1024 * 1024 && edits->bytes() <= data.size / 4) ||
             m2v85::largeDynamicSpare(vk.options.largeSparseGeometry,data.size,edits->bytes()));''')
    # Existing GeometrySpareBudget, idle checks, dirty tracking and
    # retirement are not modified; this only widens the admission gate.
    edit(root/"bridge.cpp","Mafia2 Vulkan V84 ShaderWork","Mafia2 Vulkan V85 BufferReuse",2)
    print("V85 renderer: optional large dynamic spare reuse within existing global budget")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
