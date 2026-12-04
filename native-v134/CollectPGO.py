#!/usr/bin/env python3
"""Run while V134 train APK is playing, after representative gameplay."""
import argparse
from pathlib import Path
import subprocess
import time
import zipfile
D="/sdcard/Android/data/com.mafia2re.game/files"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--serial")
    p.add_argument("--out",type=Path,default=Path("mafia2-pgo"))
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    adb=["adb"]+(["-s",a.serial] if a.serial else [])
    def call(*args,check=True):
        return subprocess.run(adb+list(args),check=check,timeout=120)
    def exists(name):
        return call("shell","test","-e",D+"/"+name,check=False).returncode==0
    if not exists("mafia2-pgo-id.txt"):
        call("shell","rm","-f",D+"/mafia2-pgo-dump.failed")
        call("shell","touch",D+"/mafia2-pgo-dump.request")
        for _ in range(120):
            if exists("mafia2-pgo-id.txt"):break
            if exists("mafia2-pgo-dump.failed"):raise RuntimeError("Profile write failed")
            time.sleep(1)
        else:raise RuntimeError("No training snapshot; ensure train APK is active")
    for name in ("mafia2-pgo-id.txt","mafia2-v134.profraw"):
        call("pull",D+"/"+name,str(a.out/name))
    if not (a.out/"mafia2-v134.profraw").stat().st_size:raise RuntimeError("Empty profile")
    archive=Path(str(a.out)+".zip")
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
        for name in ("mafia2-pgo-id.txt","mafia2-v134.profraw"):z.write(a.out/name,name)
    print("Training profile:",archive)
if __name__=="__main__":main()
