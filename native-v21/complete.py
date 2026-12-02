#!/usr/bin/env python3
"""V21: reconcile against the original working APK, extend exact instruction semantics,
and remove avoidable host/render work. Never substitute unknown operations with no-ops."""
import argparse
import collections
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile
import zipfile

MODULES = ("all","physxcore","nxcooking","apex_release","apex_clothing",
           "apex_destructible","apex_emitter","apex_iofx","apex_particles")
BASES = (0x400000,0x10000000,0x10300000,0x10400000,0x10500000,0x10600000,0x10700000,0x10800000,0x10900000)
FILES = ("mafia2.exe","PhysXCore_283.dll","NxCooking_283.dll","apex_release.dll","apex_clothing.dll","apex_destructible.dll","apex_emitter.dll","apex_iofx.dll","apex_particles.dll")
EXPECTED = (130590,10056,1225,2119,2552,3393,3043,2999,1831)
BASE_SHA = "92b4598053e93cdd5ad43934e68c2d05d5b382b5df742891025af76824b0f942"
REQUIRED = {0x0077818d,0x00780106,0x00e84ced,0x00e84cf2,0x00e8d861,0x00e8d721,0x104308e0}
TABLE = re.compile(r"\{0x([0-9a-f]{8})u, f_[0-9a-f]{8}\}")
STUB = re.compile(r'RecompUnimplemented\(c,\s*0x([0-9a-f]{8})u,\s*"([^"]+)"\)')
def edit(path, old, new):
    p=Path(path); s=p.read_text()
    if s.count(old)!=1:
        raise RuntimeError(f"Unexpected source: {p}: {old[:100]!r}")
    p.write_text(s.replace(old,new))
def reference(apk):
    with tempfile.TemporaryFile() as f, zipfile.ZipFile(apk) as z:
        with z.open("lib/arm64-v8a/libmain.so") as src:
            h=hashlib.sha256()
            while b:=src.read(1024*1024):
                h.update(b); f.write(b)
        if h.hexdigest()!=BASE_SHA:
            raise RuntimeError("Reference libmain.so differs from verified working V15 baseline")
        f.flush()
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
            hdr=struct.unpack_from("<16sHHIQQQIHHHHHH",b)
            assert hdr[0][:6]==b"\x7fELF\x02\x01" and hdr[2]==183
            sections=[struct.unpack_from("<IIQQQQIIQQ",b,hdr[6]+i*hdr[11]) for i in range(hdr[12])]
            syms=next(s for s in sections if s[1]==11)
            st=sections[syms[6]]; strings=b[st[4]:st[4]+st[5]]
            result={}
            for off in range(syms[4],syms[4]+syms[5],syms[9]):
                n,info,o,idx,va,sz=struct.unpack_from("<IBBHQQ",b,off)
                name=strings[n:strings.index(b"\0",n)].decode(errors="replace")
                if name=="g_recomp_table":
                    m="all"
                elif name.startswith("g_recomp_table_"):
                    m=name.removeprefix("g_recomp_table_")
                else:
                    continue
                if m not in MODULES: continue
                sec=sections[idx]; start=sec[4]+va-sec[3]
                assert sz%16==0 and sec[4]<=start<=sec[4]+sec[5]-sz
                vals=[v for v,_,_ in struct.iter_unpack("<IIQ",b[start:start+sz])]
                assert len(vals)==len(set(vals))==EXPECTED[MODULES.index(m)]
                result[m]=set(vals)
            assert set(result)==set(MODULES)
            assert REQUIRED<=set.union(*result.values())
            return result
def config(m):
    return "tools/recomp/game.py" if m=="all" else f"tools/recomp/{m}.py"
def current(m):
    return {int(v,16) for v in TABLE.findall((Path("build/recomp")/m/"table.c").read_text())}
def instruction_patch():
    p="third_party/x86recomp/tools/recomp.py"
    edit(p,'''        if base == "mul":
            if bits != 32:
                raise Unsupported("mul r/m8/16")''','''        if base == "mul":
            if bits == 8:
                v = self.read(ins, ops[0])
                return ("{ uint32_t p = (c->eax & 255u) * (" + v + " & 255u); "
                        "c->eax = (c->eax & 0xffff0000u) | p; c->cf = c->of = (p >> 8) != 0; }")
            if bits == 16:
                v = self.read(ins, ops[0])
                return ("{ uint32_t p = (c->eax & 65535u) * (" + v + " & 65535u); "
                        "c->eax = (c->eax & 0xffff0000u) | (p & 65535u); "
                        "c->edx = (c->edx & 0xffff0000u) | (p >> 16); c->cf = c->of = (p >> 16) != 0; }")
            if bits != 32:
                raise Unsupported("mul operand size")''')
    edit(p,'''        if base in ("div", "idiv"):
            if bits != 32:
                raise Unsupported(f"{base} r/m8/16")''','''        if base in ("div", "idiv"):
            if bits in (8, 16):
                v = self.read(ins, ops[0], bits)
                raw = "(c->eax & 65535u)" if bits == 8 else "((c->edx & 65535u) << 16) | (c->eax & 65535u)"
                n = f"(int{bits*2}_t)({raw})" if base == "idiv" else f"(uint{bits*2}_t)({raw})"
                d = f"(int{bits}_t)({v})" if base == "idiv" else f"(uint{bits}_t)({v})"
                lo = -(1 << (bits-1)) if base == "idiv" else 0
                hi = (1 << (bits-(base == "idiv"))) - 1
                trap = f'RecompUnimplemented(c, 0x{ins.address:08x}u, "x86 divide exception"); return;'
                put = ("c->eax = (c->eax & 0xffff0000u) | ((uint32_t)q & 255u) | (((uint32_t)r & 255u) << 8);"
                       if bits == 8 else "c->eax = (c->eax & 0xffff0000u) | ((uint32_t)q & 65535u); "
                       "c->edx = (c->edx & 0xffff0000u) | ((uint32_t)r & 65535u);")
                return (f"{{ int64_t n = {n}, d = {d}; if (!d) {{ {trap} }} "
                        f"int64_t q = n / d, r = n % d; if (q < {lo} || q > {hi}) {{ {trap} }} {put} }}")
            if bits != 32:
                raise Unsupported(f"{base} operand size")''')
    edit(p,'''        if base == "cmpxchg":
            if bits != 32:''','''        if base == "cmpxchg":
            if ops[0].type == X.X86_OP_REG and bits in (8, 16, 32) and X.X86_PREFIX_LOCK not in ins.prefix:
                acc = {8:"al",16:"ax",32:"eax"}[bits]
                old, src = self.read(ins, ops[0]), self.read(ins, ops[1])
                return (f"{{ uint32_t expected = {self.reg_get(acc)}, old = {old}, src = {src}; "
                        f"(void)SubFlags(c, expected, old, 0, {bits}); if (c->zf) {{ "
                        + self.write(ins, ops[0], "src") + " } else { " + self.reg_set(acc,"old") + " } }")
            if bits != 32:''')
    edit(p,'''uint32_t r = AddFlags(c, a, b, 0, 32); "
                        + self.write(ins, ops[1], "a")''','''uint32_t r = AddFlags(c, a, b, 0, " + str(bits) + "); "
                        + self.write(ins, ops[1], "a")''')
    compile(Path(p).read_text(),p,"exec")
def reconcile(apk, verify=False):
    import pefile
    ref=reference(apk)
    root=Path("build/recomp")
    reports={}
    if not verify:
        instruction_patch()
    for i,m in enumerate(MODULES):
        target=root/m
        before=current(m)
        if not verify:
            env=os.environ.copy()
            rt=Path(env["RUNNER_TEMP"])
            env["MAFIA2RE_EXE"]=str(rt/"game/pc/mafia2.exe")
            if m!="all":
                env["MAFIA2RE_"+m.upper()]=str(rt/"physx"/FILES[i])
            env["X87_EXITS_FILE"]=str((root/("x87_exits.json" if m=="all" else f"x87_exits_{m}.json")).resolve())
            os.environ.update({k:v for k,v in env.items() if k.startswith("MAFIA2RE_") or k=="X87_EXITS_FILE"})
            cfg=runpy.run_path(config(m))
            pe=pefile.PE(cfg["IMAGE"],fast_load=True)
            delta=BASES[i]-pe.OPTIONAL_HEADER.ImageBase
            for va in ref[m]:
                sec=pe.get_section_by_rva(va-BASES[i])
                assert sec is not None and sec.Characteristics & 0x20000000, f"{m}: reference target outside executable section"
            ghidra={int(l.split(",")[0],16)+delta for l in Path(cfg["FUNCTIONS_CSV"]).read_text().splitlines()[1:] if l}
            # Original dispatch table plus Ghidra's analysis, not the speculative
            # extra entries introduced by previous coverage heuristics.
            extra=Path(cfg["EXTRA_FUNCTIONS"])
            extra.parent.mkdir(parents=True,exist_ok=True)
            extra.write_text("# Verified original APK address-taken functions\n"+"".join(f"{va-delta:08x}\n" for va in sorted(ref[m]-ghidra)))
            p=Path(config(m)); p.write_text(p.read_text().replace("TRACE_HOOKS = True","TRACE_HOOKS = False"))
            for passno in (1,2):
                cmd=[sys.executable,"-I","third_party/x86recomp/tools/recomp.py","--config",config(m),"--functions","all","--split","400","--base",hex(BASES[i]),"--out",str(target)]
                log=rt/f"v21-{m}-{passno}.log"
                with log.open("w") as out:
                    subprocess.run(cmd,env=env,stdout=out,stderr=subprocess.STDOUT,check=True)
                for line in log.read_text().splitlines():
                    if re.search(r"functions in .* files|entries discovered|x87 exits:|^\s+\d+\s+\S",line):
                        print(f"{m}: {line}",flush=True)
        after=current(m)
        missing=ref[m]-after
        if missing:
            raise RuntimeError(f"{m}: {len(missing)} original entries missing; first {min(missing):08x}")
        counts=collections.Counter()
        for part in target.glob("part_*.c"):
            with part.open() as src:
                for line in src:
                    if "RecompUnimplemented(" not in line: continue
                    for addr,reason in STUB.findall(line):
                        counts[reason.split()[0]]+=1
        report={"reference":len(ref[m]),"before":len(before),"reference_missing_before":len(ref[m]-before),
                "after":len(after),"reference_missing_after":len(missing),"new":len(after-before),
                "removed_speculative":len(before-after),"remaining_traps_by_mnemonic":dict(counts)}
        reports[m]=report
        print(m,json.dumps(report,sort_keys=True),flush=True)
    total=sum(len(current(m)) for m in MODULES)
    assert total < 196608, f"Hash table over budget: {total}"
    assert REQUIRED<=set.union(*(current(m) for m in MODULES))
    if not verify:
        (root/"v21-reference-coverage.json").write_text(json.dumps(reports,indent=2))
    print(f"Verified all {sum(map(len,ref.values()))} original dispatch entries; total {total}",flush=True)
def host():
    p="src/native/d3d9.cpp"
    # FIFO already provides pacing at the refresh rate. Do not double-wait at
    # 120 FPS, but retain explicit lower frame caps.
    edit(p,'''        if (limit > 0) {
            auto now = std::chrono::steady_clock::now();
            if (now < next) std::this_thread::sleep_until(next);
            next = std::max(now, next) + std::chrono::microseconds(1000000 / limit);
        }''','''        if (limit > 0 && limit < 120) {
            auto now = std::chrono::steady_clock::now();
            if (now < next) std::this_thread::sleep_until(next);
            next = std::max(now, next) + std::chrono::nanoseconds(1000000000ll / limit);
        } else {
            next = std::chrono::steady_clock::now();
        }''')
    # No DXVK thread scan in a native Vulkan-only build.
    edit(p,"    ::PinDxvkThreads();","    // Native Vulkan has no DXVK worker threads.")
    # Keep diagnostics opt-in. Avoid atomic sampler statistics on every call.
    edit(p,"    if (uint32_t n = calls.fetch_add(1); n < 200000) {",
         '    static const bool sampler_stats = SettingInt("api_stats", 0) != 0;\n    if (uint32_t n = sampler_stats ? calls.fetch_add(1, std::memory_order_relaxed) : 200000u; n < 200000) {')
    # Buffer small append writes. Flush on the render thread at a bounded
    # cadence, not on each shader creation in a streaming burst.
    edit(p,"    g_shcat_file = fopen(\"shader_cache.bin\", \"ab\");",
         '    g_shcat_file = fopen("shader_cache.bin", "ab");\n    if (g_shcat_file) setvbuf(g_shcat_file, nullptr, _IOFBF, 64 * 1024);')
    edit(p,"    fflush(g_shcat_file);\n}\n\nvoid ShaderPrewarmStep",
         "    // Buffered catalogue writes are flushed periodically below.\n}\n\nvoid ShaderPrewarmStep")
    edit(p,'    if (!g_shcat_loaded) ShaderCacheLoad();\n    static auto started',
         '''    if (!g_shcat_loaded) ShaderCacheLoad();
    static auto last_flush = std::chrono::steady_clock::now();
    const auto now_flush = std::chrono::steady_clock::now();
    if (now_flush - last_flush >= std::chrono::seconds(10)) {
        std::lock_guard<std::mutex> lock(g_shcat_mutex);
        if (g_shcat_file) fflush(g_shcat_file);
        last_flush = now_flush;
    }
    static auto started''')
    # Avoid polling a 4 MiB hash table repeatedly for hot indirect targets.
    p="src/native/runtime.cpp"
    edit(p,"    static uint64_t hot[4096];",
         "    static uint64_t hot[4096];\n    static thread_local uint64_t local_hot[256];")
    edit(p,"    const uint64_t v = __atomic_load_n(&hot[hi], __ATOMIC_RELAXED);",
         '''    const uint32_t li = hi & 255u;
    const uint64_t lv = local_hot[li];
    if (__builtin_expect(uint32_t(lv >> 32) == target && target, 1))
        return reinterpret_cast<RecompFn>(base + intptr_t(int32_t(uint32_t(lv))));
    const uint64_t v = __atomic_load_n(&hot[hi], __ATOMIC_RELAXED);''')
    edit(p,'''    if (__builtin_expect(uint32_t(v >> 32) == target && target, 1))
        return reinterpret_cast<RecompFn>(base + intptr_t(int32_t(uint32_t(v))));''',
         '''    if (__builtin_expect(uint32_t(v >> 32) == target && target, 1)) {
        local_hot[li] = v;
        return reinterpret_cast<RecompFn>(base + intptr_t(int32_t(uint32_t(v))));
    }''')
    edit(p,'''            if (off == intptr_t(int32_t(off)))
                __atomic_store_n(&hot[hi], (uint64_t(target) << 32) | uint32_t(int32_t(off)), __ATOMIC_RELAXED);''',
         '''            if (off == intptr_t(int32_t(off))) {
                const uint64_t entry = (uint64_t(target) << 32) | uint32_t(int32_t(off));
                local_hot[li] = entry;
                __atomic_store_n(&hot[hi], entry, __ATOMIC_RELAXED);
            }''')
def renderer(root):
    p=Path(root)/"src/renderer.cpp"
    # On a nearly empty frame the extra submit costs more than it overlaps.
    # Preserve early submission for complex scenes, no graphics state change.
    edit(p,'''            (counters.draws != frame.recordingStartDraws || counters.passes != frame.recordingStartPasses)) {''',
         '''            (counters.draws - frame.recordingStartDraws >= 64 ||
             counters.passes - frame.recordingStartPasses >= 8)) {''')
    # Keep cache persistence but avoid snapshotting during continuous play
    # every five seconds; snapshots also occur at clean shutdown.
    edit(p,'''    if (frame.serial % 600 == 0)
        vk.savePipelineCache();''','''    if (frame.serial % 1800 == 0)
        vk.savePipelineCache();''')
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=("engine","verify","host","renderer"))
    a.add_argument("path",nargs="?")
    args=a.parse_args()
    if args.mode=="host": host()
    elif args.mode=="renderer": renderer(args.path)
    else: reconcile(args.path,args.mode=="verify")
