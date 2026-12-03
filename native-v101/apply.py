#!/usr/bin/env python3
"""V101: cache unchanged audio gains; optional native SIMD synthesis products."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V101 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def host(root):
    p=root/"src/native/dsound.cpp"
    s=p.read_text()
    s=edit(s,'#include "v100_work.hpp"','#include "v100_work.hpp"\n#include "v101_work.hpp"\n#include <cfenv>')
    s=edit(s,"    double pos = 0;","    m2v101::GainCache gainCache; // protected by g_mix_mutex\n    double pos = 0;")
    s=edit(s,"    memset(out, 0, size_t(len));\n    std::lock_guard<std::mutex> lock(g_mix_mutex);",
           "    memset(out, 0, size_t(len));\n    const bool normalRound=std::fegetround()==FE_TONEAREST;\n    std::lock_guard<std::mutex> lock(g_mix_mutex);")
    s=edit(s,'''        float gain = Gain(b->volume);
        int32_t pan = b->pan;
        float gl = gain * (pan > 0 ? Gain(-pan) : 1.0f), gr = gain * (pan < 0 ? Gain(pan) : 1.0f);''',
           '''        const int32_t volume=b->volume.load(), pan=b->pan.load();
        const auto gains=b->gainCache.get(volume,pan,
            normalRound && volume>=-10000 && volume<=0 && pan>=-10000 && pan<=10000,Gain);
        const float gl=gains.left,gr=gains.right;''')
    p.write_text(s)
    p=root/"src/native/m2_imports.cpp"
    s=p.read_text()
    s=edit(s,'#include "v99_work.hpp"','#include "v99_work.hpp"\n#include "v101_work.hpp"')
    s=edit(s,"    for (int j = 0; j < 16; ++j, w += 32, b += 16, out += step) {",
           '''#if defined(__aarch64__)
    static const bool neonSynth=native::SettingInt("cpu_neon_synth",0)!=0;
#else
    constexpr bool neonSynth=false;
#endif
    for (int j = 0; j < 16; ++j, w += 32, b += 16, out += step) {''')
    s=edit(s,"        for (int k = 0; k < 16; k += 2) s += w[k] * b[k] - w[k + 1] * b[k + 1];",
           "        if(neonSynth) s=m2v101::forward(w,b);\n        else for (int k = 0; k < 16; k += 2) s += w[k] * b[k] - w[k + 1] * b[k + 1];")
    s=edit(s,'''        s -= w[1] * b[0];
        for (int k = 1; k < 16; ++k) s -= w[1 - k] * b[k];''',
           '''        if(neonSynth) s=m2v101::backward(w,b);
        else {
            s -= w[1] * b[0];
            for (int k = 1; k < 16; ++k) s -= w[1 - k] * b[k];
        }''')
    p.write_text(s)
    shutil.copyfile(HERE/"work.hpp",root/"src/native/v101_work.hpp")
    print("V101: exact normal-rounding cached gains and optional SIMD synthesis")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V100 NativeAudioCPU","Mafia2 Vulkan V101 NativeSynthCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
