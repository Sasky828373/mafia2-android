#!/usr/bin/env python3
"""V103: exact single-string guest path normalization and opt-in I/O timing."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V103 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize(s):
    s=edit(s,'#include "v102_work.hpp"','#include "v102_work.hpp"\n#include "v103_work.hpp"')
    start=s.index("std::string Normalize(const std::string& path) {")
    end=s.index("\n}  // namespace",start)
    original=s[start:end]
    if "std::vector<std::string> parts;" not in original or "return r;" not in original or original.count("\n}")!=1:
        raise RuntimeError("V103: unexpected Normalize implementation")
    s=s[:start]+'''std::string Normalize(const std::string& path) {
    return m2v103::normalize(path);
}
'''+s[end:]
    s=edit(s,"K(ReadFile) {",'''bool IoStatsOn() {
    static const bool enabled=SettingInt("perf_stats",0)!=0 ||
                              SettingInt("io_stats",0)!=0 ||
        [] {
            if (FILE* f=std::fopen("mafia2-vulkan-diagnostic-full.enable","rb")) {
                std::fclose(f);return true;
            }
            return false;
        }();
    return enabled;
}
K(ReadFile) {''')
    start=s.index("K(ReadFile) {")
    end=s.index("\nK(WriteFile)",start)
    fn=s[start:end]
    fn=edit(fn,'''    auto t0 = std::chrono::steady_clock::now();
    ssize_t r = ov ? pread(f->fd, Ptr<void>(buf), n, off_t(R32(ov + 8)) | (off_t(R32(ov + 12)) << 32))
                   : read(f->fd, Ptr<void>(buf), n);
    uint64_t us = uint64_t(
        std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - t0).count());
    g_io.reads.fetch_add(1, std::memory_order_relaxed);
    if (r > 0) g_io.bytes.fetch_add(uint64_t(r), std::memory_order_relaxed);
    if (r > 0) g_io_total_bytes.fetch_add(uint64_t(r), std::memory_order_relaxed);
    if (us > 50000) g_io.slow.fetch_add(1, std::memory_order_relaxed);
    for (uint64_t m = g_io.max_us.load(std::memory_order_relaxed);
         us > m && !g_io.max_us.compare_exchange_weak(m, us, std::memory_order_relaxed);) {
    }''','''    const auto result=m2v103::readMeasured(IoStatsOn(),[&]() -> ssize_t {
        return ov ? pread(f->fd, Ptr<void>(buf), n, off_t(R32(ov + 8)) | (off_t(R32(ov + 12)) << 32))
                  : read(f->fd, Ptr<void>(buf), n);
    },[]{return std::chrono::steady_clock::now();},[](ssize_t r,auto elapsed) {
        const auto us=uint64_t(std::chrono::duration_cast<std::chrono::microseconds>(elapsed).count());
        g_io.reads.fetch_add(1, std::memory_order_relaxed);
        if (r > 0) g_io.bytes.fetch_add(uint64_t(r), std::memory_order_relaxed);
        if (r > 0) g_io_total_bytes.fetch_add(uint64_t(r), std::memory_order_relaxed);
        if (us > 50000) g_io.slow.fetch_add(1, std::memory_order_relaxed);
        for (uint64_t m = g_io.max_us.load(std::memory_order_relaxed);
             us > m && !g_io.max_us.compare_exchange_weak(m, us, std::memory_order_relaxed);) {
        }
    });
    const auto r=result.bytes;''')
    fn=edit(fn,"SetLastError(ErrnoToWin(errno));","SetLastError(ErrnoToWin(result.error));")
    s=s[:start]+fn+s[end:]
    return s
def host(root):
    p=root/"src/native/kernel32.cpp"
    s=optimize(p.read_text())
    shutil.copyfile(HERE/"work.hpp",p.parent/"v103_work.hpp")
    p.write_text(s)
    print("V103: single-string path normalization; opt-in read timing and counters; original errno retained")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V102 JobSystemCPU","Mafia2 Vulkan V103 StreamingCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
