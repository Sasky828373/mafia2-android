#!/usr/bin/env python3
"""V52: native PCM conversion and opt-in file-read profiling."""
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
    p=root/"src/native/m2_imports.cpp"
    shutil.copyfile(HERE/"audio.hpp",p.parent/"v52_audio.hpp")
    edit(p,'#include "v51_work.hpp"','#include "v51_work.hpp"\n#include "v52_audio.hpp"')
    edit(p,'''static inline int16_t SynthClip(float v, double scale) {
    long r = lrint(double(v) * scale);
    return int16_t(r > 0x7fff ? 0x7fff : r < -0x8000 ? -0x8000 : r);
}''','''static inline int16_t SynthClip(float v, double scale) {
    return m2v52::clip(v, scale);
}''')
    p=root/"src/native/kernel32.cpp"
    edit(p,'''    auto t0 = std::chrono::steady_clock::now();
    ssize_t r = ov ? pread(f->fd, Ptr<void>(buf), n, off_t(R32(ov + 8)) | (off_t(R32(ov + 12)) << 32))
                   : read(f->fd, Ptr<void>(buf), n);
    uint64_t us = uint64_t(
        std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - t0).count());''',
         '''    static const bool ioProfile = SettingInt("perf_stats", 0) != 0 ||
        SettingInt("cpu_profile", 0) != 0 ||
        access("mafia2-vulkan-diagnostic-full.enable", F_OK) == 0;
    const auto t0 = ioProfile ? std::chrono::steady_clock::now() : std::chrono::steady_clock::time_point{};
    ssize_t r = ov ? pread(f->fd, Ptr<void>(buf), n, off_t(R32(ov + 8)) | (off_t(R32(ov + 12)) << 32))
                   : read(f->fd, Ptr<void>(buf), n);
    const int readError = r < 0 ? errno : 0;
    if (ioProfile) {
    uint64_t us = uint64_t(
        std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - t0).count());''')
    edit(p,'''    static const bool trace_reads = getenv("MAFIA2RE_TRACE_READS") != nullptr;''',
         '''    }
    static const bool trace_reads = getenv("MAFIA2RE_TRACE_READS") != nullptr;''')
    edit(p,'''    if (trace_reads) Log("ReadFile(fd %d, %u bytes%s) -> %zd (ret %08x)", f->fd, n, ov ? ", overlapped" : "", r, R32(c->esp));
    if (r < 0) {
        SetLastError(ErrnoToWin(errno));''','''    if (trace_reads) Log("ReadFile(fd %d, %u bytes%s) -> %zd (ret %08x)", f->fd, n, ov ? ", overlapped" : "", r, R32(c->esp));
    if (r < 0) {
        SetLastError(ErrnoToWin(readError));''')
    print("V52: direct ARM64 PCM rounding; optional I/O timing; preserve read failure errno")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V51 NativeCopies","Mafia2 Vulkan V52 NativeAudioIO",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
