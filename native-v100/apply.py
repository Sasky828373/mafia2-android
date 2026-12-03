#!/usr/bin/env python3
"""V100: specialize native PCM mixing and skip dead audio buffer slots."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V100 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize(s):
    # Stable guest slot numbering. Only add the live iteration index if
    # every creation and release path matches the known source.
    if len(re.findall(r"\bg_buffers\s*\.\s*(?:push_back|emplace_back)\s*\(",s))!=2:
        raise RuntimeError("V100 audio slot append audit")
    if len(re.findall(r"\bg_buffers\s*\[[^\]\n]+\]\s*\.\s*reset\s*\(",s))!=1:
        raise RuntimeError("V100 audio slot release audit")
    if re.search(r"\bg_buffers\s*\.\s*(?:clear|erase|pop_back|resize|assign|swap|insert)\s*\(",s):
        raise RuntimeError("V100 unexpected audio slot mutation")
    s=edit(s,'#include "win.h"','#include "win.h"\n#include "v100_work.hpp"')
    s=edit(s,"std::vector<std::unique_ptr<Buffer>> g_buffers;  // index 0 unused (the IDirectSound object)",
           "std::vector<std::unique_ptr<Buffer>> g_buffers;  // index 0 unused (the IDirectSound object)\nm2v100::LiveSlots g_live_buffers; // g_mix_mutex, ascending guest slot order")
    s=edit(s,"for (auto& bp : g_buffers) {","for (const auto index : g_live_buffers.ordered()) {\n        auto& bp = g_buffers[index];",2)
    s=edit(s,"            g_buffers[index].reset();","            g_live_buffers.erase(index);\n            g_buffers[index].reset();")
    s=edit(s,"        g_buffers.push_back(std::move(b));","        g_buffers.push_back(std::move(b));\n        g_live_buffers.append(index);")
    s=edit(s,"""        for (int i = 0; i < frames; ++i) {
            uint32_t off = uint32_t(b->pos) / frame_bytes * frame_bytes;
            out[2 * i] += Sample(*b, off, 0) * gl;
            out[2 * i + 1] += Sample(*b, off, 1) * gr;
            b->pos += step;""","""        const auto mix=[&](auto sample) {
        for (int i = 0; i < frames; ++i) {
            sample(out+2*i);
            b->pos += step;""")
    s=edit(s,"""        if (!b->notifies.empty()) FireBetween(*b, start, uint32_t(b->pos), wrapped);""","""        };
        const auto r8=[](uint32_t a){return R8(a);};
        const auto r16=[](uint32_t a){return R16(a);};
        if (b->channels==1 && b->bits==8)
            mix([&](float* p){m2v100::mixSample<1,8>(p,uint32_t(b->pos),b->data,gl,gr,r8,r16);});
        else if (b->channels==2 && b->bits==8)
            mix([&](float* p){m2v100::mixSample<2,8>(p,uint32_t(b->pos),b->data,gl,gr,r8,r16);});
        else if (b->channels==1 && b->bits==16)
            mix([&](float* p){m2v100::mixSample<1,16>(p,uint32_t(b->pos),b->data,gl,gr,r8,r16);});
        else if (b->channels==2 && b->bits==16)
            mix([&](float* p){m2v100::mixSample<2,16>(p,uint32_t(b->pos),b->data,gl,gr,r8,r16);});
        else if (frame_bytes)
            mix([&](float* p){
                const uint32_t off=uint32_t(b->pos)/frame_bytes*frame_bytes;
                p[0]+=Sample(*b,off,0)*gl;
                p[1]+=Sample(*b,off,1)*gr;
            });
        if (!b->notifies.empty()) FireBetween(*b, start, uint32_t(b->pos), wrapped);""")
    # Keep format fields stable for the entire mixer callback. Other
    # position/notification mutations already use the same mixer mutex.
    s=edit(s,"""M(SetFormat) {
    Buffer* b = Buf(Arg(c, 0));
    if (uint32_t wfx = Arg(c, 1)) {""","""M(SetFormat) {
    Buffer* b = Buf(Arg(c, 0));
    std::lock_guard<std::mutex> lock(g_mix_mutex);
    if (uint32_t wfx = Arg(c, 1)) {""")
    return s
def host(root):
    p=root/"src/native/dsound.cpp"
    s=optimize(p.read_text())
    shutil.copyfile(HERE/"work.hpp",p.parent/"v100_work.hpp")
    p.write_text(s)
    print("V100: specialized native PCM, ordered live audio slots, synchronized format changes")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V99 NativeEngineCPU","Mafia2 Vulkan V100 NativeAudioCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
