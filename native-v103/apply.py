#!/usr/bin/env python3
"""V103: exact single-string guest path normalization and opt-in I/O timing."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V103 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def optimize(s):
    # V50 already performs single-string normalization with sufficient reserve.
    # V52 already gates clocks and all I/O statistics, preserving errno.
    # Retain both implementations; only extend the existing diagnostic switch.
    if s.count("return m2v50::normalize(path);")!=1:
        raise RuntimeError("V103: V50 normalization missing")
    if s.count("const int readError = r < 0 ? errno : 0;")!=1:
        raise RuntimeError("V103: V52 errno preservation missing")
    return edit(s,'''    static const bool ioProfile = SettingInt("perf_stats", 0) != 0 ||
        SettingInt("cpu_profile", 0) != 0 ||''','''    static const bool ioProfile = SettingInt("perf_stats", 0) != 0 ||
        SettingInt("io_stats", 0) != 0 ||
        SettingInt("cpu_profile", 0) != 0 ||''')
def host(root):
    p=root/"src/native/kernel32.cpp"
    p.write_text(optimize(p.read_text()))
    print("V103: preserve V50 path normalization and V52 read gating; add io_stats opt-in")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V102 JobSystemCPU","Mafia2 Vulkan V103 StreamingCPU",2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
