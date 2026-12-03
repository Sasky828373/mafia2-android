#!/usr/bin/env python3
"""V87: bounded exact large texture lock snapshots."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def renderer(root):
    p=root/"bridge.cpp"
    shutil.copyfile(HERE/"snapshot.hpp",root/"src/v87_snapshot.hpp")
    edit(p,'#include "src/v86_work.hpp"','#include "src/v86_work.hpp"\n#include "src/v87_snapshot.hpp"')
    edit(p,"    std::vector<unsigned char> lockedSnapshot;","    m2v87::Snapshot lockedSnapshot;")
    edit(p,'''            if (length && length<=64*1024) {
                try {
                    lockedSnapshot.assign(data.data()+offsets[sub],data.data()+end);
                } catch (const std::bad_alloc&) {
                    lockedSnapshot.clear(); // original upload fallback
                }
            }''','''#if defined(__ANDROID__)
            static const bool large = gameMarker("mafia2-vulkan-v87-large-texture-locks.enable");
#else
            constexpr bool large = false;
#endif
            if (length && length<=m2v87::Snapshot::limit(large))
                lockedSnapshot.capture(data.data()+offsets[sub],length,large);''')
    edit(p,'''            const bool unchanged=handle && !dirty && !lockedSnapshot.empty() &&
                lockedSnapshot.size()==length &&
                !std::memcmp(lockedSnapshot.data(),data.data()+offsets[sub],length);''','''            const bool unchanged=handle && !dirty &&
                lockedSnapshot.matches(data.data()+offsets[sub],length);''')
    edit(p,"        std::vector<unsigned char>().swap(lockedSnapshot);","        lockedSnapshot.clear();")
    edit(p,"Mafia2 Vulkan V86 DirectGeometry","Mafia2 Vulkan V87 TextureLocks",2)
    print("V87: byte-exact writable texture lock snapshots; global transient budget and optional 2 MiB limit")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
