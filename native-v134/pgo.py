#!/usr/bin/env python3
"""LLVM IR PGO for generated engine and optional native host, with source/toolchain identity."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

MODULES=("all","physxcore","nxcooking","apex_release","apex_clothing",
         "apex_destructible","apex_emitter","apex_iofx","apex_particles")
MAX_PROFILE=512*1024*1024

def fingerprint(root, compiler, tune, scope='engine'):
    h=hashlib.sha256()
    def feed(s):
        h.update(s.encode());h.update(b"\0")
    feed("m2v134-llvm-ir-pgo-v1; armv8.2-a+rcpc; -O2; -DRECOMP_TSO; -flto=thin; atomic")
    feed(tune)
    feed(subprocess.check_output([str(compiler),"--version"],text=True))
    paths=[]
    for name in MODULES:
        d=root/"build/recomp"/name
        if not (d/"table.c").is_file():raise ValueError("Missing generated module "+name)
        paths+=sorted(p for p in d.iterdir() if p.is_file() and p.suffix in (".c",".h"))
    paths+=sorted((root/"third_party/x86recomp/runtime").rglob("*.h"))
    if scope=="engine-host":
        feed("m2v146-host-pgo-v1; C++17 -O2; native host, same NDK")
        paths+=sorted(p for p in (root/"src/native").rglob("*")
                      if p.is_file() and p.suffix in (".cpp",".h",".hpp",".inc")
                      and p.name!="v134_pgo_id.hpp")
    for p in paths:
        feed(str(p.relative_to(root)))
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()

def extract_profile(archive, dest, identity):
    with zipfile.ZipFile(archive) as z:
        ids=[i for i in z.infolist() if i.filename=="mafia2-pgo-id.txt"]
        raws=[i for i in z.infolist() if re.fullmatch(r"[A-Za-z0-9_-]+\.profraw",i.filename)]
        if len(ids)!=1 or ids[0].file_size>128 or z.read(ids[0]).decode().strip()!=identity:
            raise ValueError("Profile identity mismatch; train same generated engine and NDK")
        if not raws or len(raws)>32 or len({i.filename for i in raws})!=len(raws):
            raise ValueError("Expected 1..32 distinct top-level .profraw files")
        if sum(i.file_size for i in raws)>MAX_PROFILE or any(not i.file_size for i in raws):
            raise ValueError("Profile data size invalid")
        paths=[]
        for i in raws:
            p=dest/i.filename
            with z.open(i) as src,p.open("xb") as out:shutil.copyfileobj(src,out)
            paths.append(p)
        return paths

def prepare(a):
    root=a.root.resolve()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    (out/"pgo-flags.txt").write_text("")
    (out/"pgo-link.txt").write_text("")
    (out/"pgo-host-flags.txt").write_text("")
    if a.mode=="normal":
        print("Normal quiet APK: no PGO instrumentation or runtime")
        return
    tool=a.ndk/"toolchains/llvm/prebuilt/linux-x86_64/bin"
    compiler=tool/"aarch64-linux-android26-clang"
    identity=fingerprint(root,compiler,a.tune,a.scope)
    (out/"pgo-profile-id.txt").write_text(identity+"\n")
    if a.mode=="train":
        (root/"src/native/v134_pgo_id.hpp").write_text('#pragma once\n#define M2V134_PGO_ID "'+identity+'"\n')
        (out/"pgo-flags.txt").write_text("-fprofile-generate -fprofile-update=atomic")
        (out/"pgo-link.txt").write_text("-fprofile-generate")
    else:
        if not a.archive:raise ValueError("PGO use needs a matching private training-profile ZIP")
        raw_dir=out/"raw";raw_dir.mkdir()
        raws=extract_profile(a.archive,raw_dir,identity)
        profile=out/"engine.profdata"
        subprocess.run([str(tool/"llvm-profdata"),"merge","-o",str(profile),*map(str,raws)],check=True)
        subprocess.run([str(tool/"llvm-profdata"),"show",str(profile)],check=True)
        (out/"pgo-flags.txt").write_text("-fprofile-use="+str(profile))
        (out/"pgo-link.txt").write_text("-fprofile-use="+str(profile))
    if a.scope=="engine-host":
        (out/"pgo-host-flags.txt").write_text((out/"pgo-flags.txt").read_text())
    obj=root/"build/android/arm64-v8a"
    for name in ("gen","genx"):
        shutil.rmtree(obj/name,ignore_errors=True)
    for f in obj.glob("*.o"):f.unlink()
    (obj/"libmain.so").unlink(missing_ok=True)
    print("PGO",a.mode,"scope",a.scope,"identity",identity)

def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);z=d/"profile.zip";out=d/"raw";out.mkdir()
        identity="a"*64
        with zipfile.ZipFile(z,"w") as a:
            a.writestr("mafia2-pgo-id.txt",identity+"\n")
            a.writestr("session.profraw",b"fixture")
            a.writestr("../escape.profraw",b"not extracted")
        assert [p.read_bytes() for p in extract_profile(z,out,identity)]==[b"fixture"]
        assert not (d/"escape.profraw").exists()
        try:extract_profile(z,out,"b"*64)
        except ValueError:pass
        else:raise AssertionError("Mismatched profile accepted")
    print("V134 profile identity and safe extraction tests passed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--mode",choices=("normal","train","use"),default="normal")
    p.add_argument("--root",type=Path,default=Path("."))
    p.add_argument("--out",type=Path)
    p.add_argument("--ndk",type=Path)
    p.add_argument("--tune",default="cortex-a76")
    p.add_argument("--archive",type=Path)
    p.add_argument("--scope",choices=("engine","engine-host"),default="engine")
    a=p.parse_args()
    if a.self_test:self_test()
    elif a.out and a.ndk:prepare(a)
    else:p.error("--out and --ndk required")
