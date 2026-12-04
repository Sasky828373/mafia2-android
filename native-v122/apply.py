#!/usr/bin/env python3
"""V122: exact checked host-object lookup and remove debug screenshot work."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V122 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/d3d9.cpp"
    s=p.read_text()
    # HostTable appends under the existing wrapper mutex. Make the
    # published high water atomic for concurrent readers; slots are
    # published before count, chunks live for the process.
    s=edit(s,"    uint32_t size_ = 0;","    std::atomic<uint32_t> size_{0};")
    s=edit(s,"        uint32_t i = size_;","        uint32_t i = size_.load(std::memory_order_relaxed);")
    s=edit(s,"        ++size_;","        size_.store(i+1,std::memory_order_release);")
    s=edit(s,"    uint32_t Append(void* p) {",'''    bool GetChecked(uint32_t i,void*& value) const {
        return m2v122::checkedLookup(i,size_.load(std::memory_order_acquire),kBits,kMask,
            [&](uint32_t chunk){return chunkFor(chunk << kBits);},value);
    }
    uint32_t Append(void* p) {''')
    s=edit(s,"    if (!g_hosts.Valid(index)) {",'''    void* host=nullptr;
    if (!g_hosts.GetChecked(index,host)) {''')
    s=edit(s,"    return Host<T>(guest);","    return static_cast<T*>(host);")
    # Quiet mode has no debug console. Disable the remaining internal
    # PPM capture work, but retain desktop tools and Android OS captures.
    s=edit(s,"void DebugAfterDraw(void* dev) {",'''void DebugAfterDraw(void* dev) {
    if constexpr (m2v117::quiet) { (void)dev; return; }''')
    s=edit(s,"void MaybeScreenshot(IDirect3DDevice9* dev) {",'''void MaybeScreenshot(IDirect3DDevice9* dev) {
    if constexpr (m2v117::quiet) { (void)dev; return; }''')
    s=edit(s,"void DebugDrawShot(int n) {",'''void DebugDrawShot(int n) {
    if constexpr (m2v117::quiet) { (void)n; return; }''')
    s=edit(s,"    MaybeScreenshot(dev);","    if constexpr (!m2v117::quiet) MaybeScreenshot(dev);")
    # Preserve A/B graphics controls and explicit render settings.
    # These three reporters were already inactive in quiet mode.
    s=edit(s,"    RtLog();","    if constexpr (!m2v117::quiet) RtLog();")
    s=edit(s,"    ApiLog(frame);","    if constexpr (!m2v117::quiet) ApiLog(frame);")
    s=edit(s,"    GpuFrame(dev, frame);","    if constexpr (!m2v117::quiet) GpuFrame(dev, frame);")
    shutil.copyfile(HERE/"host_lookup.hpp",p.parent/"v122_host_lookup.hpp")
    p.write_text('#include "v122_host_lookup.hpp"\n'+s)
    p=root/"src/native/d3d9_gen.inc"
    s=p.read_text()
    s=edit(s,"DebugAfterDraw(Host<IDirect3DDevice9>(Arg(c, 0)));",
             "if constexpr (!m2v117::quiet) DebugAfterDraw(Host<IDirect3DDevice9>(Arg(c, 0)));")
    p.write_text(s)
    print("V122: one checked mutable slot load, atomic publication, no production debug screenshot polling or draw counter")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V121 BuildFix","Mafia2 Vulkan V122 QuietLookup",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
