#!/usr/bin/env python3
"""Explicit single-option GPU A/B experiment. Restart after marker changes."""
import argparse
from pathlib import Path
import subprocess
import sys
BASE="/sdcard/Android/data/com.mafia2re.game/files"
MARKERS={
    "batch":"mafia2-vulkan-v108-batch.enable",
    "overwrite":"mafia2-vulkan-v108-overwrite.enable",
    "shaders":"mafia2-vulkan-v93-performance-passes.enable",
}
CONFLICTS=("mafia2-gfx-reference.enable","mafia2-vulkan-v84-performance-shaders.enable",*MARKERS.values())
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=MARKERS)
    p.add_argument("--serial")
    p.add_argument("--seconds",type=int,default=90)
    p.add_argument("--out",type=Path,default=Path("mafia2-port-ab"))
    a=p.parse_args()
    if not 10<=a.seconds<=900:p.error("seconds: 10..900")
    adb=["adb"]+(["-s",a.serial] if a.serial else [])
    def exists(name):
        return subprocess.run(adb+["shell","test","-e",BASE+"/"+name],timeout=15).returncode==0
    def shell(*args):
        subprocess.run(adb+["shell",*args],check=True,timeout=15)
    shell("test","-d",BASE)
    conflicts=[m for m in CONFLICTS if exists(m)]
    if conflicts:p.error("Existing conflicting markers: "+", ".join(conflicts))
    sample=[sys.executable,str(Path(__file__).with_name("measure_external.py")),
            "--seconds",str(a.seconds),"--out",str(a.out)]
    if a.serial:sample+=["--serial",a.serial]
    input("Start normal APK, load same save, warm up, return here and press Enter. ")
    subprocess.run(sample+["--label",a.mode+"-baseline"],check=True)
    name=MARKERS[a.mode]
    created=False
    try:
        shell("touch",BASE+"/"+name);created=True
        input("Fully close and restart game, load same save, match thermal start. Press Enter. ")
        subprocess.run(sample+["--label",a.mode+"-experiment"],check=True)
    finally:
        if created:
            shell("rm","-f",BASE+"/"+name)
            print("Experiment marker removed. Restart game to restore normal rendering.")
    print("Compare CSV medians and actual FPS, visual correctness and temperatures; missing metrics are not zero.")
if __name__=="__main__":main()
