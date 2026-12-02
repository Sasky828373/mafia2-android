#!/usr/bin/env python3
"""Find address-taken x86 entries missed by function-boundary heuristics.

Use the exact PE and the already decoded native translation as evidence.
Never execute unknown code or replace missing functions with no-ops.
"""
import argparse
import collections
import json
import re
import runpy
import struct
import bisect
import sys
from pathlib import Path

import capstone
from capstone import x86_const as X
import pefile

TABLE = re.compile(r"\{0x([0-9a-f]{8})u, f_[0-9a-f]{8}\}")
INS = re.compile(r"/\*\s*([0-9a-f]{8}):\s+([^*]*)\*/")
HEX = re.compile(r"0x([0-9a-f]{6,8})\b")
MOVES = {"mov", "movabs", "push", "lea"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--base", required=True, type=lambda s: int(s, 0))
    p.add_argument("--required", action="append", default=[], type=lambda s: int(s, 0))
    p.add_argument("--vtable", action="append", default=[], type=lambda s: int(s, 0))
    a = p.parse_args()
    cfg = runpy.run_path(a.config)
    pe = pefile.PE(cfg["IMAGE"], fast_load=True)
    original = pe.OPTIONAL_HEADER.ImageBase
    delta = a.base - original
    sections = [(original + s.VirtualAddress, s.get_data()[:s.Misc_VirtualSize], s)
                for s in pe.sections]
    executable = [(v, b) for v, b, s in sections if s.Characteristics & 0x20000000]
    def code(v):
        return next((b[v-lo:v-lo+16] for lo,b in executable if lo <= v < lo+len(b)), b"")
    def in_code(v):
        return any(lo <= v < lo+len(b) for lo,b in executable)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    known = {int(x,16)-delta for x in TABLE.findall((a.out/"table.c").read_text())}
    decoded = set()
    immediate = set()
    for part in a.out.glob("part_*.c"):
        with part.open() as f:
            for line in f:
                m = INS.search(line)
                if not m:
                    continue
                addr = int(m[1],16)-delta
                decoded.add(addr)
                if m[2].split()[0] not in MOVES:
                    continue
                if not any(in_code(int(h,16)-delta) and int(h,16)-delta not in known
                           for h in HEX.findall(m[2])):
                    continue
                ins = next(md.disasm(code(addr), addr, count=1), None)
                if ins is None:
                    continue
                for op in ins.operands:
                    if op.type == X.X86_OP_IMM and op.size == 4:
                        immediate.add(op.imm & 0xffffffff)
                    elif ins.mnemonic == "lea" and op.type == X.X86_OP_MEM and not op.mem.base and not op.mem.index:
                        immediate.add(op.mem.disp & 0xffffffff)
    candidates = collections.defaultdict(set)
    def add(v, why):
        if v not in known and in_code(v):
            candidates[v].add(why)
    for v in immediate:
        add(v,"decoded-address-operand")
    # Real pointer tables, including entries inside a Ghidra function's body.
    # An isolated data pointer is accepted if it points to an existing decoded
    # instruction boundary. A run of adjacent executable pointers also admits
    # unaligned function starts not seen by the earlier decoder.
    for lo,b,s in sections:
        if not b or s.Name.rstrip(b"\0") in (b".reloc", b".rsrc", b".debug"):
            continue
        is_exec = bool(s.Characteristics & 0x20000000)
        for alignment in (range(4) if is_exec else (0,)):
            n = (len(b)-alignment)//4
            if n <= 0:
                continue
            prev = False
            last = 0
            for (v,) in struct.iter_unpack("<I", memoryview(b)[alignment:alignment+4*n]):
                valid = in_code(v)
                if valid and not is_exec and v in decoded:
                    add(v,"data-to-decoded-instruction")
                if valid and prev:
                    add(last,"adjacent-code-pointers")
                    add(v,"adjacent-code-pointers")
                prev,last = valid,v
    # Relocation-backed absolute pointers are strong evidence in rebased DLLs.
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_BASERELOC"]])
    for block in getattr(pe,"DIRECTORY_ENTRY_BASERELOC",[]):
        for r in block.entries:
            if r.type == 3:
                b = pe.get_data(r.rva,4)
                if len(b)==4:
                    add(struct.unpack("<I",b)[0],"PE-HIGHLOW-relocation")
    # Exported entry points and TLS callbacks.
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_TLS"]])
    for sym in getattr(getattr(pe,"DIRECTORY_ENTRY_EXPORT",None),"symbols",[]):
        if not sym.forwarder:
            add(original+sym.address,"PE-export")
    tls = getattr(pe,"DIRECTORY_ENTRY_TLS",None)
    if tls:
        addr = tls.struct.AddressOfCallBacks
        if addr:
            for i in range(256):
                b = pe.get_data(addr-original+4*i,4)
                if len(b)!=4:
                    break
                v = struct.unpack("<I",b)[0]
                if not v:
                    break
                add(v,"TLS-callback")
    # Vtable address observed in both crashes. Walk its actual pointer run.
    for addr in a.vtable:
        for i in range(512):
            b = pe.get_data(addr-delta-original+4*i,4)
            if len(b)!=4:
                break
            v = struct.unpack("<I",b)[0]
            if not in_code(v):
                break
            add(v,"observed-vtable")
    for addr in a.required:
        v=addr-delta
        if not in_code(v):
            raise RuntimeError(f"Required address outside executable sections: {addr:08x}")
        add(v,"observed-crash")
    accepted, rejected = {}, {}
    for v, reasons in sorted(candidates.items()):
        ins = next(md.disasm(code(v),v,count=1),None)
        if ins is None or ins.mnemonic in ("int3","ud2","hlt") or code(v)[:2] == b"\0\0":
            rejected[v] = sorted(reasons)
            if "observed-crash" in reasons:
                raise RuntimeError(f"Invalid observed callback: {v+delta:08x}")
            continue
        # Reject isolated instruction immediates that have no independently
        # decoded boundary or corroborating pointer-table/relocation evidence,
        # unless they look like a real entry (push, mov, jmp, stack setup).
        if reasons == {"decoded-address-operand"} and v not in decoded and ins.mnemonic not in (
                "push","mov","jmp","sub","lea","xor","test","cmp","ret","call"):
            rejected[v] = sorted(reasons)
            continue
        accepted[v] = sorted(reasons)
    if len(accepted)>50000:
        raise RuntimeError('Unexpected candidate explosion before preflight')
    # Preflight candidate translations with the real recompiler before adding them.
    # The original Ghidra boundaries are kept, so extra entries cannot truncate existing functions.
    sys.path.insert(0, str(Path('third_party/x86recomp/tools').resolve()))
    import recomp
    recomp.load_config(str(Path(a.config).resolve()))
    recomp.rebase(a.base)
    recomp.relocate_pe(pe)
    starts = sorted(set(recomp.load_all_starts()))
    compiled = {v+delta for v in known | set(accepted)}
    for v in list(accepted):
        target = v+delta
        idx = bisect.bisect_right(starts, target)
        size = starts[idx]-target if idx < len(starts) else 32
        try:
            fc = recomp.FunctionCompiler(md, pe, target, size, compiled)
            if not fc.ins or fc.ins[0].address != target:
                raise ValueError('empty entry')
            fc.compile()
            if fc.unsupported:
                raise ValueError('unsupported instructions')
        except Exception as exc:
            if 'observed-crash' in accepted[v]:
                raise RuntimeError(f'Required callback cannot be translated: {target:08x}') from exc
            rejected[v] = accepted.pop(v) + ['translation-preflight-rejected']
    extra = Path(cfg["EXTRA_FUNCTIONS"])
    old = {int(l,16) for l in extra.read_text().splitlines() if l.strip() and not l.startswith("#")} if extra.exists() else set()
    extra.write_text("# Existing and independently discovered address-taken entries\n" +
                     "".join(f"{v:08x}\n" for v in sorted(old|set(accepted))))
    report = {"known":len(known),"decoded":len(decoded),
              "accepted":{f"{v+delta:08x}":r for v,r in accepted.items()},
              "rejected":{f"{v+delta:08x}":r for v,r in rejected.items()}}
    (a.out/"indirect-coverage.json").write_text(json.dumps(report,indent=2))
    print(f"{a.out.name}: {len(known)} existing, {len(decoded)} decoded boundaries, "
          f"{len(accepted)} additional candidates, {len(rejected)} rejected")
    print("Evidence:", dict(collections.Counter(r for rs in accepted.values() for r in rs)))
    if len(accepted)>50000:
        raise RuntimeError("Unexpected candidate explosion; review coverage before linking")

if __name__ == "__main__":
    main()
