#!/usr/bin/env python3
"""V86: direct large geometry and preserve render passes on explicit exact full copies."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/d3d9.cpp"
    shutil.copyfile(HERE/"work.hpp",p.parent/"v86_work.hpp")
    edit(p,'#include "v37_query_cache.hpp"','#include "v37_query_cache.hpp"\n#include "v86_work.hpp"')
    edit(p,"if (!enabled || !size || size > 2u * 1024 * 1024) return nullptr;",
           "if (!enabled || !size || size > m2v86::MaxGeometry) return nullptr;")
    print("V86 host: direct geometry API accepts bounded large buffers")
def renderer(root):
    p=root/"bridge.cpp"
    shutil.copyfile(HERE/"work.hpp",root/"src/v86_work.hpp")
    edit(p,"struct GuestGeometryApi {",'#include "src/v86_work.hpp"\nstruct GuestGeometryApi {')
    # Include outside any bridge namespace to keep standard library declarations
    # and shared helpers in the same scope as the host.
    s=p.read_text()
    inc='#include "src/v86_work.hpp"\n'
    s=s.replace(inc,"",1)
    p.write_text(inc+s)
    edit(p,'''        constexpr std::size_t Budget = 96 * 1024 * 1024;
        auto& api = guestGeometryApi();
        if (size && size <= 2 * 1024 * 1024 && api.allocate && api.release) {
            auto used = api.liveBytes.load(std::memory_order_relaxed);
            while (used <= Budget - size) {''','''        static const std::size_t limit = [] {
            if (auto* marker=std::fopen("mafia2-vulkan-v86-large-direct.enable","rb")) {
                std::fclose(marker);
                return m2v86::MaxGeometry;
            }
            return std::size_t(2u*1024*1024);
        }();
        auto& api = guestGeometryApi();
        if (m2v86::geometryFits(size,0,limit) && api.allocate && api.release) {
            auto used = api.liveBytes.load(std::memory_order_relaxed);
            while (m2v86::geometryFits(size,used,limit)) {''')
    # Keep every existing V31 attachment, coverage, pending clear,
    # image revision, layout and same-format safety check.
    edit(p,"            const bool safeRepeatedCopy = !a && !b && &from != &to &&",
           """            const bool fullRects = m2v86::fullRect(a,from.info.Width,from.info.Height) &&
                m2v86::fullRect(b,to.info.Width,to.info.Height);
            const bool safeRepeatedCopy = fullRects && &from != &to &&""")
    edit(p,"Mafia2 Vulkan V85 BufferReuse","Mafia2 Vulkan V86 DirectGeometry",2)
    print("V86 renderer: optional direct 16 MiB geometry, exact explicit full-copy pass preservation")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
