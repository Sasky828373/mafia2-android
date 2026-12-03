#!/usr/bin/env python3
"""Compare the V35 inflate experiment with the compiled V35 AArch64 fallback.

Usage: python3 tools/difftest/check_v35_inflate.py APK ZLIB_1_2_3_SOURCE
Requires Unicorn 2.1, a Linux C/C++ toolchain and the APK from Actions run 47085295452.
"""

import argparse
from ctypes import CDLL, POINTER, byref, c_uint, c_ushort, c_void_p, cast, create_string_buffer
import hashlib
from pathlib import Path
import random
import re
import runpy
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

from unicorn import UC_ARCH_ARM64, UC_HOOK_CODE, UC_HOOK_MEM_INVALID, UC_MODE_ARM, Uc
from unicorn.arm64_const import (
    UC_ARM64_REG_LR,
    UC_ARM64_REG_PC,
    UC_ARM64_REG_SP,
    UC_ARM64_REG_X0,
    UC_CPU_ARM64_MAX,
)

# The binary hash and offsets are for the V35 Actions artifact identified above.
ROOT = Path(__file__).resolve().parents[2]
BASELINE_SHA256 = "50f5b8a8df2f0256bb459dde92b8514286e6ea676555e71f2a3b0e859eb9d42a"
GUEST_BASE = 0x1000000000
GUEST_STREAM = 0x10000
GUEST_STATE = 0x11000
GUEST_INPUT = 0x20000
GUEST_OUTPUT = 0x40000
GUEST_WINDOW = 0x50000
GUEST_LITERAL_CODES = 0x60000
GUEST_DISTANCE_CODES = 0x62000
GUEST_STACK = 0x70ff0
INFLATE_ENTRY = 0x20f87e0
INFLATE_END = 0x20f9ee0
INFLATE_GATE = 0x16bd510
HOST_RETURN = 0x80000000
GUEST_RETURN = 0x1234abcd


def pack(*words):
    return struct.pack("<" + "I" * len(words), *words)

def words(data):
    return struct.unpack("<" + "I" * (len(data)//4), data)

def make_table(lib, kind, root, lengths):
    entries = create_string_buffer(8192)
    pointer = cast(entries, c_void_p)
    bits = c_uint(root)
    work = (c_ushort * len(lengths))()
    assert lib.inflate_table(kind, (c_ushort * len(lengths))(*lengths), len(lengths), byref(pointer), byref(bits), work) == 0
    return entries.raw, bits.value

def fixed(zlib_ref):
    values = re.findall(r"{(\d+),(\d+),(\d+)}", (zlib_ref / "inffixed.h").read_text())
    entries = [struct.pack("<BBH", *map(int, t)) for t in values]
    assert len(entries) == 544
    return [(b"".join(entries[:512]), 9), (b"".join(entries[512:]), 5)]

def table_reader(lib, zlib_ref, data):
    pos = 0
    def read(n):
        nonlocal pos
        value = sum(((data[(pos + i)//8] >> ((pos+i) % 8)) & 1) << i for i in range(n))
        pos += n
        return value
    read(1)
    kind = read(2)
    if kind == 1:
        tables = fixed(zlib_ref)
    elif kind == 2:
        nlen, ndist, ncode = read(5) + 257, read(5) + 1, read(4) + 4
        order = [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15]
        lengths = [0]*19
        for i in range(ncode):
            lengths[order[i]] = read(3)
        counts = [lengths.count(i) for i in range(8)]
        counts[0] = 0
        code, codes = 0, {}
        for length in range(1,8):
            code = (code + counts[length-1]) << 1
            for symbol, size in enumerate(lengths):
                if size == length:
                    codes[(code, length)] = symbol
                    code += 1
            code -= counts[length]
        lengths = []
        while len(lengths) < nlen + ndist:
            code = 0
            for length in range(1,8):
                code = (code << 1) + read(1)
                if (code,length) in codes:
                    symbol = codes[(code,length)]
                    break
            else:
                raise ValueError("Invalid tree")
            if symbol == 16:
                lengths += [lengths[-1]] * (read(2) + 3)
            elif symbol == 17:
                lengths += [0] * (read(3) + 3)
            elif symbol == 18:
                lengths += [0] * (read(7) + 11)
            else:
                lengths.append(symbol)
        assert len(lengths) == nlen + ndist
        tables = [make_table(lib, 1, 9, lengths[:nlen]), make_table(lib, 2, 6, lengths[nlen:])]
    else:
        return None
    bytes_used = (pos+7)//8
    remaining_bits = bytes_used*8-pos
    held = (data[bytes_used-1] >> (8-remaining_bits)) if remaining_bits else 0
    return kind, tables, bytes_used, held, remaining_bits

def arm_context(module):
    u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    u.ctl_set_cpu_model(UC_CPU_ARM64_MAX)
    u.mem_map(INFLATE_ENTRY & ~4095, 0x3000)
    with module.open("rb") as f:
        f.seek(INFLATE_ENTRY - 0x4000)
        u.mem_write(INFLATE_ENTRY, f.read(INFLATE_END - INFLATE_ENTRY))
    sub_flags = 0x20da0d0
    u.mem_map(sub_flags & ~4095, 0x1000)
    with module.open("rb") as f:
        f.seek(sub_flags - 0x4000)
        u.mem_write(sub_flags, f.read(0x20da150 - sub_flags))
    u.mem_map(INFLATE_GATE & ~4095, 0x1000)
    u.mem_write(INFLATE_GATE,b"\x00\x00\x80\x52\xc0\x03\x5f\xd6")  # disable the experiment in the reference path
    u.mem_map(GUEST_BASE + GUEST_STREAM, 0x61000)
    u.mem_map(0x90000000, 0x10000)
    u.mem_map(HOST_RETURN, 4096)
    u.hook_add(UC_HOOK_MEM_INVALID, report_invalid)
    move_thunk = 0x4b94140
    u.mem_map(move_thunk & ~4095, 4096)
    u.mem_write(move_thunk, b"\xc0\x03\x5f\xd6")
    u.hook_add(UC_HOOK_CODE, memmove, begin=move_thunk, end=move_thunk)
    return u


def report_invalid(uc, typ, address, size, value, user):
    print("fault",typ,hex(address), "pc",hex(uc.reg_read(UC_ARM64_REG_PC)),
          "lr",hex(uc.reg_read(UC_ARM64_REG_LR)), "sp",hex(uc.reg_read(UC_ARM64_REG_SP)))
    return False

def memmove(uc, address, size, user):
    # The fallback calls the port's existing NativeMemmove cdecl helper.
    ctx = uc.reg_read(UC_ARM64_REG_X0)
    guest_esp = words(uc.mem_read(ctx + 16, 4))[0]
    ret, dest, source, n = words(uc.mem_read(GUEST_BASE + guest_esp, 16))
    assert 0 < n <= 258
    uc.mem_write(GUEST_BASE + dest, bytes(uc.mem_read(GUEST_BASE + source, n)))
    uc.mem_write(ctx, pack(dest))
    uc.mem_write(ctx + 16, pack(guest_esp + 4))
    uc.mem_write(ctx + 40, pack(ret))

def compare(arm, lib, raw, room, tables, hold, bits, dictionary=b"", write=0):
    raw += bytes(8)
    lcode, lb = tables[0]
    dcode, db = tables[1]
    result = (c_uint * 6)()
    output = create_string_buffer(room)
    lib.run_decode(raw,len(raw),hold,bits,output,room,0,lcode,lb,dcode,db,result)
    arm.mem_write(GUEST_BASE + GUEST_INPUT, raw)
    arm.mem_write(GUEST_BASE + GUEST_LITERAL_CODES,lcode)
    arm.mem_write(GUEST_BASE + GUEST_DISTANCE_CODES,dcode)
    st = [0] * 23
    fields = {0: 18, 5: 32768, 14: hold, 15: bits, 19: GUEST_LITERAL_CODES,
              20: GUEST_DISTANCE_CODES, 21: lb, 22: db}
    for index, value in fields.items():
        st[index] = value
    if dictionary:
        assert len(dictionary) == 32768
        st[10:14] = [32768, 32768, write, GUEST_WINDOW]
        rotated = dictionary[-write:] + dictionary[:-write] if write else dictionary
        arm.mem_write(GUEST_BASE + GUEST_WINDOW, rotated)

    def invoke(advanced, available, produced, held, in_bits, prefix):
        state_input = st.copy()
        state_input[14:16] = [held, in_bits]
        arm.mem_write(GUEST_BASE + GUEST_OUTPUT, prefix + bytes(room - len(prefix)))
        arm.mem_write(GUEST_BASE + GUEST_STREAM, pack(GUEST_INPUT + advanced,available,0,GUEST_OUTPUT + produced,room - produced,0,0,GUEST_STATE))
        arm.mem_write(GUEST_BASE + GUEST_STATE, pack(*state_input))
        arm.mem_write(GUEST_BASE + GUEST_STACK,pack(GUEST_RETURN,GUEST_STREAM,room))
        ctx=0x90001000
        arm.mem_write(ctx,pack(0,0,0,0x44444444,GUEST_STACK,0x55555555,0x66666666,0x77777777)+bytes(400))
        arm.reg_write(UC_ARM64_REG_X0, ctx)
        arm.reg_write(UC_ARM64_REG_SP, 0x9000fff0)
        arm.reg_write(UC_ARM64_REG_LR, HOST_RETURN)
        arm.emu_start(INFLATE_ENTRY,HOST_RETURN,timeout=500_000,count=10_000_000)
        assert int(arm.reg_read(UC_ARM64_REG_SP)) == 0x9000fff0
        result_ctx=words(arm.mem_read(ctx,44))
        assert result_ctx[3:8] == (0x44444444,GUEST_STACK + 4,0x55555555,0x66666666,0x77777777)
        assert result_ctx[10] == GUEST_RETURN
        z4=words(arm.mem_read(GUEST_BASE + GUEST_STREAM,20))
        final=words(arm.mem_read(GUEST_BASE + GUEST_STATE,64))
        sample = (z4[0]-GUEST_INPUT,z4[1],z4[3]-GUEST_OUTPUT,final[14],final[15],final[0])
        return sample, bytes(arm.mem_read(GUEST_BASE + GUEST_OUTPUT, sample[2]))

    original, expected=invoke(0,len(raw),0,hold,bits,b"")
    if result[5] == 2:
        assert dictionary
        candidate, part = invoke(*result[:5], output.raw[:result[2]])
    else:
        candidate = (*result[:5],11 if result[5] == 1 else 18)
        part = output.raw[:result[2]]
    assert original == candidate, (original, candidate)
    assert expected == part
    return part, result[5]

def samples(arm, lib, zlib_ref):
    rng = random.Random(360)
    stats = {}
    for strategy in (zlib.Z_FIXED, zlib.Z_DEFAULT_STRATEGY):
        for i in range(36):
            n = 900 + 37*i
            phrases = (b"Vito Empire Bay " * 199)[:n]
            letter = bytes(rng.randrange(24) + 65 for _ in range(n))
            repeating = (rng.randbytes(64 + i) * 50)[:n]
            data = (phrases,letter,repeating)[i % 3]
            coder = zlib.compressobj(6,zlib.DEFLATED,-15,8,strategy)
            raw = coder.compress(data)+coder.flush()
            head = table_reader(lib, zlib_ref, raw)
            assert head
            kind,tables,used,hold,bits = head
            for room in (258, 768, len(data) + 258):
                out, stop = compare(arm, lib, raw[used:],room,tables,hold,bits)
                assert out and data.startswith(out)
                if stop == 1:
                    assert out == data
                stats[(kind,stop)] = stats.get((kind,stop),0)+1
    print("V35 shipped AArch64 fallback vs V35 native decoder; identical cursor, result mode, and output:",stats)

    window_cases = 0
    for i in range(24):
        dictionary = rng.randbytes(32768)
        data = rng.randbytes(3 + i) + dictionary[-(1024 + i * 19):]
        coder = zlib.compressobj(6,zlib.DEFLATED,-15,8,zlib.Z_FIXED,zdict=dictionary)
        raw = coder.compress(data)+coder.flush()
        head = table_reader(lib, zlib_ref, raw)
        assert head
        kind,tables,used,hold,bits = head
        for offset in (0, 7, 1337):
            out, stop = compare(arm, lib, raw[used:],len(data) + 258,tables,hold,bits,dictionary,offset)
            assert stop == 2 and out == data, (stop,len(out),len(data),offset)
            window_cases += 1
    print("V35 decoder hands off and resumes correctly against the original AArch64 fallback on", window_cases, "valid dictionary cases")

WRAPPER = r"""
#include "inflate_under_test.hpp"

extern "C" void run_decode(const std::uint8_t* input, unsigned count, unsigned hold, unsigned bits,
        std::uint8_t* output, unsigned room, unsigned history, const std::uint8_t* lens, unsigned lb,
        const std::uint8_t* dists, unsigned db, unsigned* result) {
    auto r = m2inflate35::run({input, count, hold, bits}, output, room, history, lens, lb, dists, db, 32768);
    result[0] = r.cursor.input - input;
    result[1] = r.cursor.remaining;
    result[2] = r.produced;
    result[3] = r.cursor.hold;
    result[4] = r.cursor.bits;
    result[5] = static_cast<unsigned>(r.stop);
}
"""

def make_decoder(work, zlib_ref):
    decoder = runpy.run_path(str(ROOT / "native-v35/streaming.py"))["INFLATE"]
    (work / "inflate_under_test.hpp").write_text(decoder)
    (work / "wrapper.cpp").write_text(WRAPPER)
    subprocess.run(["cc", "-O2", "-fPIC", "-c", str(zlib_ref / "inftrees.c"),
                    "-o", "inftrees.o"], cwd=work, check=True)
    subprocess.run(["c++", "-std=c++17", "-O2", "-fPIC", "-shared", "wrapper.cpp",
                    "inftrees.o", "-o", "compare.so"], cwd=work, check=True)
    lib = CDLL(str(work / "compare.so"))
    lib.inflate_table.argtypes = [
        c_uint, POINTER(c_ushort), c_uint, POINTER(c_void_p), POINTER(c_uint), POINTER(c_ushort),
    ]
    lib.run_decode.argtypes = [
        c_void_p, c_uint, c_uint, c_uint, c_void_p, c_uint, c_uint,
        c_void_p, c_uint, c_void_p, c_uint, POINTER(c_uint),
    ]
    lib.run_decode.restype = None
    return lib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("zlib_1_2_3", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled.")
    zlib_ref = args.zlib_1_2_3.resolve()
    with tempfile.TemporaryDirectory(prefix="mafia2-inflate-") as directory:
        work = Path(directory)
        module = work / "libmain.so"
        with zipfile.ZipFile(args.apk) as apk, apk.open("lib/arm64-v8a/libmain.so") as source, module.open("wb") as out:
            shutil.copyfileobj(source, out)
        with module.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != BASELINE_SHA256:
                parser.error("The APK's libmain.so differs from the verified V35 build.")
        samples(arm_context(module), make_decoder(work, zlib_ref), zlib_ref)


if __name__ == "__main__":
    main()
