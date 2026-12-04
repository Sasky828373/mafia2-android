#!/usr/bin/env python3
"""V139: exact native PCM interior-block mixing."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError(f"V139 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/dsound.cpp"
    s=p.read_text()
    for proof in ("std::lock_guard<std::mutex> lock(g_mix_mutex);",
                  "b->pos -= b->bytes;", "FireBetween(*b, start, uint32_t(b->pos), wrapped);",
                  "const float gl=gains.left,gr=gains.right;"):
        if proof not in s: raise RuntimeError("V139 missing audio contract: "+proof)
    s=edit(s,"""        const auto mix=[&](auto sample) {
        for (int i = 0; i < frames; ++i) {
            sample(out+2*i);
            b->pos += step;""","""        const auto mix=[&](auto sample) {
        if (m2v139::mixInterior(out,frames,b->pos,step,b->bytes,frame_bytes,sample)) return;
        for (int i = 0; i < frames; ++i) {
            sample(out+2*i,uint32_t(b->pos));
            b->pos += step;""")
    for channels,bits in ((1,8),(2,8),(1,16),(2,16)):
        old=f"mix([&](float* p){{m2v100::mixSample<{channels},{bits}>(p,uint32_t(b->pos),b->data,gl,gr,r8,r16);}});"
        new=f"mix([&](float* p,uint32_t pos){{m2v100::mixSample<{channels},{bits}>(p,pos,b->data,gl,gr,r8,r16);}});"
        s=edit(s,old,new)
    s=edit(s,"""            mix([&](float* p){
                const uint32_t off=uint32_t(b->pos)/frame_bytes*frame_bytes;""","""            mix([&](float* p,uint32_t pos){
                const uint32_t off=pos/frame_bytes*frame_bytes;""")
    shutil.copyfile(HERE/"pcm_block.hpp",p.parent/"v139_pcm_block.hpp")
    p.write_text('#include "v139_pcm_block.hpp"\n'+s)
    print("V139: native integer PCM block cursor, original wrap/resample/notify fallback")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V138 FiberCPU","Mafia2 Vulkan V139 PCMBlock",2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
