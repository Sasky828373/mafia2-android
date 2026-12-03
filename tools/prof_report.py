#!/usr/bin/env python3
"""Profile report for the Android build: reads the game's log from the phone (or a saved logcat file), maps the CPU
profiler's libmain offsets to function names with the unstripped library, and prints where the time goes.

  tools/prof_report.py [--serial S] [--log FILE] [--last N] [--symbols V36-engine-symbols.txt]

CPU samples are grouped by symbol. "via" rows are attributed through a caller in libmain. The profiler
rounds direct samples down to a 64-byte bucket, so a bucket at a function boundary can be ambiguous.
Use the symbol table shipped with the APK that produced the log.
"""
import argparse
import bisect
import collections
import os
from pathlib import Path
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "build/android/arm64-v8a/libmain.so")
NDK_NM = os.path.expanduser("~/Android/Sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-nm")

def adb(serial, *args):
    cmd = ["adb"] + (["-s", serial] if serial else []) + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=60).stdout

def symbols(table, library, nm):
    if table:
        lines = Path(table).read_text().splitlines()
    else:
        lines = subprocess.check_output([nm, "-n", "--defined-only", library], text=True).splitlines()
    syms = []
    for line in lines:
        fields = line.split()
        if len(fields) >= 3 and fields[1] in ("t", "T", "w", "W"):
            syms.append((int(fields[0], 16), fields[2]))
    if not syms:
        raise ValueError("No function symbols found in " + str(table or library))
    syms.sort(key=lambda symbol: symbol[0])
    return [address for address, _ in syms], [name for _, name in syms]


def demangle(name):
    if not name.startswith("_Z"):
        return name
    try:
        return subprocess.run(["c++filt", name], capture_output=True, text=True).stdout.strip()[:70]
    except OSError:
        return name

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial")
    ap.add_argument("--log")
    ap.add_argument("--last", type=int, default=3)
    source = ap.add_mutually_exclusive_group()
    source.add_argument("--lib", help="unstripped library that produced the log")
    source.add_argument("--symbols", help="symbol table from the same GitHub Actions APK artifact")
    ap.add_argument("--nm", help="nm executable for --lib")
    a = ap.parse_args()
    if a.last < 1:
        ap.error("--last must be positive")
    text = Path(a.log).read_text(errors="replace") if a.log else adb(a.serial, "logcat", "-d", "-s", "mafia2re")
    lines = [re.sub(r"^.*?mafia2re: ", "", line) for line in text.splitlines()]
    if a.symbols:
        version = re.fullmatch(r"(V\d+)-engine-symbols\.txt", Path(a.symbols).name)
        recorded = set(re.findall(r"(?m)^(?:Build: |# )Mafia2 Vulkan (V\d+)\b", text))
        if version and recorded and recorded != {version[1]}:
            ap.error(f"symbol table is {version[1]}, log reports {', '.join(sorted(recorded))}")
    # CPU reports
    reports, cur = [], None
    for l in lines:
        if l.startswith("profile: ") and "samples" in l:
            cur = {"head": l, "items": [], "threads": None}
            reports.append(cur)
        elif l.startswith("profile threads:") and reports:
            reports[-1]["threads"] = l
        elif l.startswith("profile:") and cur is not None:
            cur["items"] += re.findall(r" (c?)([0-9a-f]+):(\d+)", l)
    if reports:
        try:
            addrs, names = symbols(a.symbols, a.lib or LIB, a.nm or NDK_NM)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            ap.error(str(error))
        use = reports[-a.last:]
        per = collections.Counter()
        total = 0
        for r in use:
            m = re.search(r"profile: (\d+) samples", r["head"])
            total += int(m.group(1)) if m else 0
            for via, off, cnt in r["items"]:
                o = int(off, 16)
                i = bisect.bisect_right(addrs, o) - 1
                fn = demangle(names[i]) if i >= 0 else "?"
                per[("via " if via else "") + fn] += int(cnt)
        print(f"CPU: {total} samples (1 ms of CPU each) in the last {len(use)} reports")
        for fn, cnt in per.most_common(40):
            print(f"  {100.0 * cnt / max(total, 1):5.1f}%  {fn}")
        names_by_tid = {}
        pid = adb(a.serial, "shell", "pidof", "com.mafia2re.game").strip() if not a.log else ""
        if pid:
            for row in adb(a.serial, "shell", "ps", "-T", "-p", pid).splitlines()[1:]:
                p = row.split()
                if len(p) >= 10:
                    names_by_tid[p[2]] = p[-1]
        th = collections.Counter()
        for r in use:
            if r["threads"]:
                for tid, cnt in re.findall(r" (\d+):(\d+)", r["threads"]):
                    th[tid] += int(cnt)
        print("Threads (share of samples):")
        for tid, cnt in th.most_common(10):
            print(f"  {100.0 * cnt / max(total, 1):5.1f}%  {tid} {names_by_tid.get(tid, '')}")
    else:
        print("CPU: no profile reports (cpu_profile = 1 in mafia2re.ini?)")
    gpu = [i for i, l in enumerate(lines) if l.startswith("gpu: frame")]
    for i in gpu[-2:]:
        print(lines[i])
        for l in lines[i + 1:i + 13]:
            if l.startswith("gpu:   "):
                print(" ", l[4:])
    perf = [l for l in lines if l.startswith("perf:")]
    print("Perf:", *perf[-4:], sep="\n  ")

main()
