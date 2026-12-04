#!/usr/bin/env python3
"""V108: remove per-shader file open/close; isolate larger GPU experiments."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V108 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"src/v43_shader_cache.hpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v108_work.hpp")
    edit(p,'#include "v84_policy.hpp"','#include "v84_policy.hpp"\n#include "v108_work.hpp"')
    edit(p,'    const bool performance;','    const bool performance;\n    m2v108::AppendFile appendFile;')
    # The cache is optional. Its existing mutex serializes all file access.
    # Preserve the exact header, checksum and per-record flush.
    edit(p,'''        FILE* f=std::fopen(path,"ab");
        if(!f)return;
        const Header h{Magic,static_cast<uint32_t>(n),static_cast<uint32_t>(out.size()),0,
                       hash(out.data(),out.size(),key)};
        const bool ok=std::fwrite(&h,1,sizeof(h),f)==sizeof(h)&&
            std::fwrite(input,4,n,f)==n&&std::fwrite(out.data(),4,out.size(),f)==out.size();
        const int closed=std::fclose(f);
        if(!ok||closed){appendable=false;return;}''','''        const Header h{Magic,static_cast<uint32_t>(n),static_cast<uint32_t>(out.size()),0,
                       hash(out.data(),out.size(),key)};
        if(!appendFile.append(path,&h,sizeof(h),input,4*n,out.data(),4*out.size())){
            appendable=false;return;
        }''')
    # Compute the already verified input hash once at load, not twice.
    edit(p,'''               hash(r.output.data(),h.b,hash(r.input.data(),h.a))!=h.checksum) {appendable=false;break;}
            records.emplace(hash(r.input.data(),h.a),std::move(r));''','''               false) {appendable=false;break;}
            const auto key=hash(r.input.data(),h.a);
            if(hash(r.output.data(),h.b,key)!=h.checksum){appendable=false;break;}
            records.emplace(key,std::move(r));''')
    edit(p,'''(!r.output.empty()&&r.output[0]!=0x07230203u)||
               false)''','''(!r.output.empty()&&r.output[0]!=0x07230203u))''')
    p=root/"bridge.cpp"
    edit(p,'#include "src/v107_work.hpp"','#include "src/v107_work.hpp"\n#include "src/v108_work.hpp"')
    # Keep the old strict renderer as default and legacy handling intact.
    # V24's eligibility checks still apply to every selected draw.
    edit(p,'''                o.batchAdjacentIndexedDraws = false;
                o.earlyCutoutTests = false;
                o.earlyOpaqueDepth = false;
                o.discardFullOverwrite = false;''','''                const auto work108=m2v108::policy(
                    gameMarker("mafia2-gfx-reference.enable"),false,
                    gameMarker("mafia2-vulkan-v108-batch.enable"),
                    gameMarker("mafia2-vulkan-v108-overwrite.enable"));
                o.batchAdjacentIndexedDraws = work108.batch;
                o.earlyCutoutTests = false;
                o.earlyOpaqueDepth = false;
                o.discardFullOverwrite = work108.overwrite;
                if(work108.batch) logError("V108","isolated adjacent indexed batching requested");
                if(work108.overwrite) logError("V108","isolated full-overwrite experiment requested");''')
    edit(p,'''            if (o.graphicsReference) {
                o.strictEarlyReadDepth=false;''','''            if (o.graphicsReference) {
                o.batchAdjacentIndexedDraws=false;
                o.discardFullOverwrite=false;
                o.strictEarlyReadDepth=false;''')
    edit(p,"Mafia2 Vulkan V107 RenderWork","Mafia2 Vulkan V108 RenderSubmit",2)
    print("V108: persistent shader-cache append stream, single load hash, isolated batch/overwrite modes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
