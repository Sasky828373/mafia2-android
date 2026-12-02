import sys, os, zipfile, subprocess, tempfile, pathlib, re, copy
src, engine, out = sys.argv[1:]
tc = pathlib.Path(os.environ["NDK"])/"toolchains/llvm/prebuilt/linux-x86_64/bin"
def run(tool,*args):
    return subprocess.check_output([str(tc/tool),*map(str,args)],text=True)
def exports(p):
    return {l.split()[-1].split("@")[0] for l in run("llvm-nm","-D","--defined-only",p).splitlines() if l.split()}
def needed(p):
    return set(re.findall(r"Shared library: \[([^\]]+)\]",run("llvm-readelf","-d",p)))
entry="lib/arm64-v8a/libmain.so"
with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(src) as z:
    old=pathlib.Path(d)/"old.so"; old.write_bytes(z.read(entry))
    new=pathlib.Path(d)/"new.so"
    subprocess.check_call([str(tc/"llvm-strip"),"--strip-unneeded","-o",str(new),engine])
    required={x for x in exports(old) if x.startswith("Java_") or x in {"SDL_main","JNI_OnLoad"}}
    missing=required-exports(new)
    if missing: raise RuntimeError("Host JNI ABI mismatch: "+", ".join(sorted(missing)))
    deps=needed(new)
    if "libm2d3d9.so" not in deps or any("dxvk" in x.lower() for x in deps): raise RuntimeError("Native renderer dependency mismatch")
    system={"libc.so","libm.so","libdl.so","liblog.so","libandroid.so","libz.so","libvulkan.so","libatomic.so"}
    bundled={pathlib.Path(n).name for n in z.namelist() if n.startswith("lib/arm64-v8a/")}
    if deps-system-bundled: raise RuntimeError("Missing APK dependencies: "+str(deps-system-bundled))
    with zipfile.ZipFile(out,"w",allowZip64=True) as w:
        for i in z.infolist():
            if i.filename.startswith("META-INF/"): continue
            w.writestr(copy.copy(i),new.read_bytes() if i.filename==entry else z.read(i))
    with zipfile.ZipFile(out) as w:
        assert w.testzip() is None
        for n in w.namelist():
            if n!=entry: assert w.read(n)==z.read(n),n
    print("Native dependency and JNI export checks passed; other APK payloads unchanged.")
