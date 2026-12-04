#!/usr/bin/env python3
"""Exercise corrected V122/V123 host patch on source-derived fixtures."""
from pathlib import Path
import tempfile
import runpy
import subprocess
import os
ROOT=Path(__file__).resolve().parents[1]
v122=runpy.run_path(str(ROOT/"native-v122/apply.py"))["host"]
v123=runpy.run_path(str(ROOT/"native-v123/apply.py"))["host"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    d=root/"src/native"
    d.mkdir(parents=True)
    (d/"v117_quiet.hpp").write_text((ROOT/"native-v117/quiet.hpp").read_text())
    (d/"d3d9.cpp").write_text(r'''
#include "v117_quiet.hpp"
#include <atomic>
#include <cassert>
#include <cstdint>
struct HostTable { std::atomic<uint32_t> size_{0}; bool TryGet(unsigned,void*&){return true;} } g_hosts;
bool TryLookup(unsigned index){void* object=nullptr;return g_hosts.TryGet(index, object);}
struct IDirect3DDevice9{};
unsigned work=0;
void DebugAfterDraw(void* dev) { (void)dev;++work; }
void MaybeScreenshot(IDirect3DDevice9* dev) { (void)dev;++work; }
void DebugDrawShot(int n) { (void)n;++work; }
void RtLog(){++work;}
void ApiLog(unsigned frame){(void)frame;++work;}
void GpuFrame(IDirect3DDevice9* dev,unsigned frame){(void)dev;(void)frame;++work;}
unsigned Arg(void*,unsigned){return 0;}
template<class T> T* Host(unsigned){++work;return nullptr;}
#include "d3d9_gen.inc"
void present(IDirect3DDevice9* dev,unsigned frame){
    RtLog();
    ApiLog(frame);
    MaybeScreenshot(dev);
    GpuFrame(dev, frame);
}
int main(){
    present(nullptr,1);
    draw(nullptr);
    DebugDrawShot(3);
    assert(work==(m2v117::quiet?0u:7u));
}
''')
    (d/"d3d9_gen.inc").write_text('void draw(void* c) { DebugAfterDraw(Host<IDirect3DDevice9>(Arg(c, 0))); }\n')
    (d/"runtime.cpp").write_text(r'''
#include "v117_quiet.hpp"
#include <cstdio>
#include <cstdint>
#include <cassert>
struct Ctx{unsigned ecx=1;};
unsigned work=0;
struct Trace{bool log=true;unsigned last_ecx=0;} t;
extern "C" void RecompTrace(Ctx* c, uint32_t va) {
    (void)va;
    ++work;
    if (t.log) {
        static FILE* f = nullptr;
        static uint64_t seq = 0;
        fprintf(f,"%llu",(unsigned long long)seq++);
        fflush(f);
    }
    t.last_ecx = c->ecx;
}
int main(){
    Ctx c;RecompTrace(&c,42);
    assert(work==(m2v117::quiet?0u:1u));
    assert(t.last_ecx==(m2v117::quiet?0u:1u));
}
''')
    v122(root)
    v123(root)
    for name in ("d3d9.cpp","runtime.cpp"):
        for extra in ([],["-DM2V117_TEST_QUIET"]):
            binary=root/"test"
            subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O2","-Wall","-Wextra","-Werror",*extra,str(d/name),"-o",str(binary)],check=True)
            subprocess.run([str(binary)],check=True)
print("V123: corrected V122/V123 real patch integration in quiet and desktop modes passed")
