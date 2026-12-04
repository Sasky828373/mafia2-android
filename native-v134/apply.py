#!/usr/bin/env python3
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V134 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/kernel32.cpp"
    s=p.read_text()
    for proof in ("if (!manual) state = false;","if (pred()) return true;",
                  "std::lock_guard<std::mutex> lock(g_kernel_mutex);",
                  "struct Event : KObject {"):
        if proof not in s:raise RuntimeError("V134 event contract missing: "+proof)
    s=edit(s,"        e->state = true;\n        e->Notify();",
           "        m2v134::setEvent(e->state,[&]{e->Notify();});",2)
    shutil.copyfile(HERE/"event.hpp",p.parent/"v134_event.hpp")
    p.write_text('#include "v134_event.hpp"\n'+s)
    p=root/"src/native/main.cpp"
    s=p.read_text()
    s=edit(s,"    g_data_dir = base;",
        """    g_data_dir = base;
#ifdef M2V134_PGO_TRAIN
    m2v134::startTraining();
#endif""")
    shutil.copyfile(HERE/"pgo_runtime.hpp",p.parent/"v134_pgo_runtime.hpp")
    p.write_text('#ifdef M2V134_PGO_TRAIN\n#include "v134_pgo_runtime.hpp"\n#endif\n'+s)
    print("V134: exact event transitions and training-only PGO export")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V133 RevisionBounds","Mafia2 Vulkan V134 CrossPort",2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
