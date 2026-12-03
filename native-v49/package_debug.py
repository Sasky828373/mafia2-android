import sys, zipfile, pathlib, copy, struct
src, layers, out=sys.argv[1:]
entry="lib/arm64-v8a/libVkLayer_khronos_validation.so"
with zipfile.ZipFile(layers) as l:
    hits=[n for n in l.namelist() if n.endswith("/arm64-v8a/libVkLayer_khronos_validation.so") or n=="arm64-v8a/libVkLayer_khronos_validation.so"]
    assert len(hits)==1,hits
    layer=l.read(hits[0])
    assert layer[:4]==b"\x7fELF" and layer[4]==2 and layer[5]==1 and struct.unpack_from("<H",layer,18)[0]==183
with zipfile.ZipFile(src) as z, zipfile.ZipFile(out,"w",allowZip64=True) as w:
    for i in z.infolist():
        if i.filename==entry or i.filename.startswith("META-INF/"):continue
        w.writestr(copy.copy(i),z.read(i))
    w.writestr(entry,layer,compress_type=zipfile.ZIP_STORED)
with zipfile.ZipFile(src) as z,zipfile.ZipFile(out) as w:
    assert w.testzip() is None
    assert w.read(entry)==layer
    for n in z.namelist():
        if n!=entry and not n.startswith("META-INF/"):assert w.read(n)==z.read(n),n
print("V49 official ARM64 validation library packaged; all original APK payloads preserved.")
