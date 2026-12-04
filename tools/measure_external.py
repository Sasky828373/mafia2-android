#!/usr/bin/env python3
"""Read-only ADB CPU/GPU sampling. No application log, root or settings changes.
Run from Termux/PC with Python 3 and an already connected adb device.
"""
import argparse
import csv
import json
import re
import statistics
import subprocess
import time
from pathlib import Path

PACKAGE = "com.mafia2re.game"
REMOTE = r'''
pids=$(pidof com.mafia2re.game 2>/dev/null)
set -- $pids
if [ "$#" -ne 1 ]; then echo "PID unavailable"; exit 1; fi
echo "PID $1"
echo "HZ $(getconf CLK_TCK 2>/dev/null)"
printf "STAT "; cat "/proc/$1/stat" 2>/dev/null || echo unavailable
for f in gpu_busy_percentage gpubusy gpuclk; do
    printf "%s " "$f"
    cat "/sys/class/kgsl/kgsl-3d0/$f" 2>/dev/null || echo unavailable
done
'''
def parse(raw):
    values = {}
    for line in raw.splitlines():
        key, _, val = line.partition(" ")
        values[key] = val.strip()
    pid = values.get("PID", "")
    if not pid.isdigit():
        raise ValueError("Game process unavailable or multiple matching processes")
    hz = values.get("HZ", "")
    hz = int(hz) if hz.isdigit() and int(hz) > 0 else None
    stat = values.get("STAT", "")
    ticks = start = None
    if ")" in stat:
        # /proc/pid/stat: comm can contain spaces and closing parentheses.
        f = stat[stat.rfind(")") + 1:].split()
        if len(f) >= 20:
            ticks = int(f[11]) + int(f[12])  # fields 14 and 15
            start = int(f[19])              # field 22
    gpu = values.get("gpu_busy_percentage", "")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*%?", gpu)
    percent = float(m.group(1)) if m else None
    if percent is not None and not 0 <= percent <= 100:
        percent = None
    pair = values.get("gpubusy", "")
    m = re.fullmatch(r"(\d+)\s+(\d+)", pair)
    busy, total = map(int, m.groups()) if m else (None, None)
    if total is not None and (not total or busy > total):
        busy = total = None
    clk = values.get("gpuclk", "")
    return dict(pid=int(pid), hz=hz, ticks=ticks, start=start,
                gpu_reported_percent=percent, kgsl_busy_raw=busy,
                kgsl_total_raw=total, gpuclk_hz=int(clk) if clk.isdigit() else None)

def self_test():
    f = ["R"] + ["0"] * 19
    f[11], f[12], f[19] = "123", "45", "999"
    a = parse("PID 55\nHZ 100\nSTAT 55 (name with ) parens) " + " ".join(f) +
              "\ngpu_busy_percentage 87 %\ngpubusy 12 20\ngpuclk 500000000\n")
    assert a["ticks"] == 168 and a["start"] == 999 and a["hz"] == 100
    assert a["gpu_reported_percent"] == 87 and a["kgsl_busy_raw"] == 12
    b = parse("PID 55\nHZ \nSTAT unavailable\ngpu_busy_percentage unavailable\ngpubusy 0 0\ngpuclk unavailable")
    assert b["ticks"] is None and b["hz"] is None and b["gpu_reported_percent"] is None
    assert b["kgsl_busy_raw"] is None
    print("External sampler parser checks passed")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--serial")
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--interval", type=float, default=2)
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--out", type=Path, default=Path("mafia2-external"))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    if not 10 <= a.seconds <= 900 or not 1 <= a.interval <= 10:
        ap.error("seconds: 10..900; interval: 1..10")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", a.label):
        ap.error("label must be letters, digits, hyphens or underscores")
    cmd = ["adb"] + (["-s", a.serial] if a.serial else [])
    def adb(*args, check=True):
        r = subprocess.run(cmd + list(args), capture_output=True, text=True, timeout=30)
        if check and r.returncode:
            raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "ADB failed")
        return r.stdout
    a.out.mkdir(parents=True, exist_ok=True)
    prefix = a.out / a.label
    output = Path(str(prefix) + ".csv")
    if output.exists():
        ap.error("label already exists; choose a fresh label")
    thermal_before = adb("shell", "dumpsys", "thermalservice", check=False)
    Path(str(prefix) + "-thermal-before.txt").write_text(thermal_before)
    begin = time.monotonic()
    previous = None
    rows = []
    try:
        while True:
            t0 = time.monotonic()
            data = parse(adb("shell", REMOTE))
            now = (t0 + time.monotonic()) / 2
            data["elapsed_s"] = round(now - begin, 4)
            data["cpu_one_core_percent"] = None
            if previous:
                old_t, old = previous
                if data["pid"] != old["pid"] or data["start"] != old["start"]:
                    raise RuntimeError("Game restarted; do not combine this run")
                if data["ticks"] is not None and old["ticks"] is not None and data["hz"] == old["hz"] and data["hz"]:
                    delta = data["ticks"] - old["ticks"]
                    if delta >= 0:
                        data["cpu_one_core_percent"] = round(100 * delta / data["hz"] / (now - old_t), 2)
            rows.append(data)
            previous = now, data
            if time.monotonic() - begin >= a.seconds:
                break
            time.sleep(max(0, a.interval - (time.monotonic() - t0)))
    finally:
        if rows:
            with output.open("x", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        Path(str(prefix) + "-thermal-after.txt").write_text(adb("shell", "dumpsys", "thermalservice", check=False))
    result = {}
    for key in ("cpu_one_core_percent", "gpu_reported_percent", "gpuclk_hz"):
        v = [r[key] for r in rows if r[key] is not None]
        result[key] = {"samples": len(v), "median": statistics.median(v) if v else None}
    result["notes"] = [
        "CPU percent uses one core=100%; not percent of total SoC capacity.",
        "GPU percentage is driver-reported if readable; raw gpubusy pairs are retained, not assumed cumulative or interval.",
        "Null means unavailable. Do not treat as zero.",
        "Record actual FPS separately; same route, graphics, driver, frame cap and thermal start required.",
        "This sampler changes no settings and enables no in-game logging."
    ]
    Path(str(prefix) + "-summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
