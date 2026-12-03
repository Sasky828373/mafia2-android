#!/usr/bin/env python3
"""V35: measured streaming, uniform and query work; guarded native DEFLATE experiment."""
from pathlib import Path
import re
import sys

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

INFLATE=r'''
#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace m2inflate35 {
// Decode the existing guest zlib's already-built Huffman tables. No new
// compressed format, no changes to the checksum or outer inflate state.
struct Code { std::uint8_t op, bits; std::uint16_t val; };
static_assert(sizeof(Code)==4);
struct Cursor {
    const std::uint8_t* input;
    std::size_t remaining;
    std::uint32_t hold, bits;
    bool ensure(unsigned n) {
        while (bits < n) {
            if (!remaining) return false;
            hold |= std::uint32_t(*input++) << bits;
            --remaining;
            bits += 8;
        }
        return true;
    }
    std::uint32_t peek(unsigned n) const {
        return hold & ((1u << n)-1);
    }
    bool take(unsigned n, std::uint32_t& v) {
        if (n > 15 || !ensure(n)) return false;
        v=peek(n); hold >>= n; bits -= n; return true;
    }
    void normalize() {
        const auto whole=bits/8;
        input -= whole; remaining += whole; bits -= whole*8;
        hold &= (1u << bits)-1;
    }
};
inline bool entry(const std::uint8_t* table, unsigned index, Code& out) {
    if (index >= 2048) return false;
    std::memcpy(&out, table + std::size_t(index)*4, 4);
    return out.bits > 0 && out.bits <= 15;
}
inline bool decode(Cursor& c, const std::uint8_t* table, unsigned root, Code& out) {
    if (!c.ensure(root) || !entry(table,c.peek(root),out)) return false;
    std::uint32_t ignored;
    if (!c.take(out.bits,ignored)) return false;
    if (out.op && out.op < 16) {
        const unsigned extra=out.op;
        const unsigned offset=out.val;
        if (!c.ensure(extra) || !entry(table,offset+c.peek(extra),out) ||
            !c.take(out.bits,ignored)) return false;
        if (out.op && out.op < 16) return false;
    }
    return true;
}
inline void copyMatch(std::uint8_t* out, unsigned distance, unsigned length) {
    if (distance == 1) {
        std::memset(out,out[-1],length);
        return;
    }
    unsigned copied=std::min(distance,length);
    std::memcpy(out,out-distance,copied);
    while (copied < length) {
        const unsigned n=std::min(copied,length-copied);
        std::memcpy(out+copied,out,n);
        copied += n;
    }
}
enum class Stop { bounds, end, fallback };
struct Result {
    Cursor cursor;
    std::size_t produced;
    Stop stop;
};
inline Result run(Cursor c, std::uint8_t* out, std::size_t space,
                  std::size_t history, const std::uint8_t* lens, unsigned lb,
                  const std::uint8_t* dists, unsigned db, unsigned dmax) {
    std::size_t produced=0;
    Stop stop=Stop::bounds;
    while (c.remaining>=6 && space-produced>=258) {
        const Cursor saved=c;
        Code len{}, dist{};
        std::uint32_t extra=0;
        if (!decode(c,lens,lb,len)) { c=saved; stop=Stop::fallback; break; }
        if (!len.op) {
            if (len.val>255) { c=saved; stop=Stop::fallback; break; }
            out[produced++]=static_cast<std::uint8_t>(len.val);
            continue;
        }
        if (!(len.op&16)) {
            if (len.op&32) { stop=Stop::end; break; }
            c=saved; stop=Stop::fallback; break;
        }
        if (!c.take(len.op&15,extra)) { c=saved; stop=Stop::fallback; break; }
        const unsigned length=len.val+extra;
        if (length<3 || length>258 || !decode(c,dists,db,dist) ||
            !(dist.op&16) || !c.take(dist.op&15,extra)) {
            c=saved; stop=Stop::fallback; break;
        }
        const unsigned distance=dist.val+extra;
        // The uncommon circular-window path and malformed inputs are
        // handled by the original guest code, starting at this exact symbol.
        if (!distance || distance>32768 || distance>dmax ||
            distance>history+produced) {
            c=saved; stop=Stop::fallback; break;
        }
        copyMatch(out+produced,distance,length);
        produced += length;
    }
    c.normalize();
    return {c,produced,stop};
}
} // namespace m2inflate35
'''

def host():
    p="src/native/d3d9.cpp"
    # Reset old not-ready state when the query is reissued. A completed
    # query must never be reported pending just because its earlier issue was.
    edit(p,'''    if (!(flags & D3DISSUE_BEGIN) || q->GetType() != D3DQUERYTYPE_OCCLUSION) return;
    std::lock_guard<std::mutex> lock(g_query_mutex);
    g_queries[q].faked = g_rt_is_occlusion && SkipOcclusionPass();''','''    if (!(flags & (D3DISSUE_BEGIN | D3DISSUE_END)) || q->GetType() != D3DQUERYTYPE_OCCLUSION) return;
    std::lock_guard<std::mutex> lock(g_query_mutex);
    auto& state = g_queries[q];
    state.miss_frame = ~0ull;
    state.misses_this_frame = 0;
    if (flags & D3DISSUE_BEGIN)
        state.faked = g_rt_is_occlusion && SkipOcclusionPass();''')
    # Combine the two common-case map locks. At regular intervals ask
    # for the real result rather than creating a self-inflicted 64-call spin.
    edit(p,'''    QueryState* st = nullptr;
    if (type == D3DQUERYTYPE_OCCLUSION) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        st = &g_queries[q];  // node-based map: the pointer stays valid
        if (st->faked) {
            if (Arg(c, 1) && Arg(c, 2) >= 4) W32(Arg(c, 1), 1000u);
            Return(c, 0, 4);
            return;
        }
    }''','''    QueryState* st = nullptr;''')
    edit(p,'''    if (occ_honest && st && repoll_cache) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (st->miss_frame == frame && st->misses_this_frame < 64) {''','''    if (type == D3DQUERYTYPE_OCCLUSION) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        st = &g_queries[q];
        if (st->faked) {
            if (Arg(c, 1) && Arg(c, 2) >= 4) W32(Arg(c, 1), 1000u);
            Return(c, 0, 4);
            return;
        }
        const uint64_t frame = g_frames.load(std::memory_order_relaxed);
        if (occ_honest && repoll_cache && !(flags & D3DGETDATA_FLUSH) &&
            st->miss_frame == frame && st->misses_this_frame < 64 &&
            (st->misses_this_frame & 7u) != 0) {''')
    edit(p,'''    if (spinning && Arg(c, 1) && Arg(c, 2) >= 4) {''','''    if (r == S_OK && st) {
        std::lock_guard<std::mutex> lock(g_query_mutex);
        st->miss_frame = ~0ull;
        st->misses_this_frame = 0;
    }
    if (spinning && Arg(c, 1) && Arg(c, 2) >= 4) {''')
    # Preserve the old bounded anti-hang behavior for exceptional pending
    # queries; ordinary ready results now clear the pending cache.
    p="src/native/m2_imports.cpp"
    edit(p,'''    if (n) memmove(native::Ptr<void>(dst), native::Ptr<void>(src), n);''','''    if (n && dst != src) {
        auto* d = native::Ptr<void>(dst);
        const auto* s = native::Ptr<void>(src);
        const uint64_t distance = dst > src ? uint64_t(dst) - src : uint64_t(src) - dst;
        if (distance >= n) std::memcpy(d, s, n);
        else std::memmove(d, s, n);
    }''')
    Path("src/native/m2_inflate35.h").write_text(INFLATE)
    edit(p,'#include "m2_octree.h"','#include "m2_octree.h"\n#include "m2_inflate35.h"')
    # Keep the new native decoder an explicit first-run experiment until
    # the exact guest build has passed a scene/streaming comparison.
    with Path(p).open("a") as out:
        out.write(r'''
extern "C" int Gate_Inflate35(Ctx* c) {
    static const bool enabled = native::SettingInt("v35_native_inflate", 0) != 0 || [] {
        if (FILE* f=std::fopen("mafia2-v35-native-inflate.enable","rb")) {
            std::fclose(f); return true;
        }
        return false;
    }();
    if (!enabled) return 0;
    const uint32_t z=native::Arg(c,0), start=native::Arg(c,1);
    if (!z || z>UINT32_MAX-28) return 0;
    const uint32_t state=R32(z+28);
    if (!state || state>UINT32_MAX-0x58 || R32(state)!=18) return 0;
    const uint32_t in=R32(z), availIn=R32(z+4), out=R32(z+12), availOut=R32(z+16);
    const uint32_t hold=R32(state+0x38), bits=R32(state+0x3c);
    const uint32_t lens=R32(state+0x4c), dists=R32(state+0x50);
    const uint32_t lb=R32(state+0x54), db=R32(state+0x58), dmax=R32(state+0x14);
    if (!in || !out || availIn<6 || availOut<258 || start<availOut ||
        start-availOut>=out || bits>7 || (hold>>bits)!=0 ||
        !lens || !dists || lens>UINT32_MAX-8192 || dists>UINT32_MAX-8192 ||
        !lb || lb>9 || !db || db>6 || !dmax || dmax>32768 ||
        uint64_t(in)+availIn>UINT32_MAX || uint64_t(out)+availOut>UINT32_MAX)
        return 0;
    const auto history=start-availOut;
    const auto overlap=[](uint32_t a,uint32_t n,uint32_t b,uint32_t m) {
        return uint64_t(a)<uint64_t(b)+m && uint64_t(b)<uint64_t(a)+n;
    };
    if (overlap(in,availIn,out-history,start) || overlap(out,availOut,state,0x5c) ||
        overlap(out,availOut,z,32) || overlap(out,availOut,lens,8192) ||
        overlap(out,availOut,dists,8192)) return 0;
    auto r=m2inflate35::run({native::Ptr<const uint8_t>(in),availIn,hold,bits},
        native::Ptr<uint8_t>(out),availOut,history,native::Ptr<const uint8_t>(lens),lb,
        native::Ptr<const uint8_t>(dists),db,dmax);
    if (r.stop==m2inflate35::Stop::fallback && !r.produced) return 0;
    W32(z,native::Addr(r.cursor.input));
    W32(z+4,static_cast<uint32_t>(r.cursor.remaining));
    W32(z+12,out+static_cast<uint32_t>(r.produced));
    W32(z+16,availOut-static_cast<uint32_t>(r.produced));
    W32(state+0x38,r.cursor.hold);
    W32(state+0x3c,r.cursor.bits);
    if (r.stop==m2inflate35::Stop::fallback) return 0;
    if (r.stop==m2inflate35::Stop::end) W32(state,11);
    c->ret_target=Pop32(c);
    return 1;
}
''')
    # Patch just the verified function in the generated C after cache
    # restore; no regeneration of unrelated game or PhysX translation.
    needle=re.compile(r"\bvoid f_00616960\(Ctx\* c\)\s*\{")
    hits=[]
    for f in Path("build/recomp/all").glob("part_*.c"):
        s=f.read_text()
        m=needle.search(s)
        if m:
            hits.append(f)
            f.write_text(s[:m.end()]+'\n    { extern int Gate_Inflate35(Ctx*); if (Gate_Inflate35(c)) return; }\n'+s[m.end():])
    if len(hits)!=1:
        raise RuntimeError(f"V35 expected one inflate_fast function, got {hits}")
    print("V35 host: real query repoll and invalidation, disjoint memory copies, optional native inflate gate")

def renderer(root):
    root=Path(root); p=root/"src/renderer.cpp"
    edit(p,'''std::array<UniformSnapshot, 2048> uniformSnapshots{};''','''std::array<UniformSnapshot, 4096> uniformSnapshots{};''')
    edit(p,'''constexpr std::uint32_t ShadowBudget = 1024 * 1024;''','''constexpr std::uint32_t ShadowBudget = 2 * 1024 * 1024;''')
    # The completed spare's host-cached bytes may be older than the active
    # version but can already equal parts of the new dirty union. Compare
    # only bounded ranges in ordinary cached memory, never GPU/WC reads.
    edit(p,'''            const auto bytes = uploadEdits(spare.slice, spare.edits);
            std::swap(versions.active, spare.slice);''','''            const auto& sparePage = vk.geometryPages[spare.slice.page].buffer;
            const GeometryEdits* required = &spare.edits;
            GeometryEdits exactSpare;
            if (sparePage.hostCached && spare.edits.bytes() <= 1024 * 1024) {
                const auto* old = static_cast<const std::uint8_t*>(sparePage.mapped) + spare.slice.offset;
                for (const auto& range : spare.edits) {
                    if (!std::memcmp(old + range.first, incoming + range.first, range.end - range.first))
                        continue;
                    work::changedGeometryBlocks(old, incoming, range.first, range.end,
                        [&](std::size_t a, std::size_t b) { exactSpare.add(a, b); });
                }
                required = &exactSpare;
            }
            const auto bytes = required->empty() ? 0 : uploadEdits(spare.slice, *required);
            std::swap(versions.active, spare.slice);''')
    edit(root/"bridge.cpp","Mafia2 Vulkan V34 DeepDiagnostics","Mafia2 Vulkan V35 StreamingWork",2)
    (root/"tests/v35_inflate.hpp").write_text(INFLATE)
    (root/"tests/v35_inflate.cpp").write_text(r'''
#include "v35_inflate.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
    using namespace m2inflate35;
    // Exhaustively check the native overlapping LZ copy for all DEFLATE
    // lengths, representative distances and guard bytes.
    for (unsigned distance=1; distance<=512; ++distance)
        for (unsigned length=3; length<=258; ++length) {
            std::vector<std::uint8_t> a(distance+length+2), b;
            for (unsigned i=0;i<distance;++i) a[i]=std::uint8_t(i*47+11);
            a[distance+length]=0xaa; a[distance+length+1]=0x55;
            b=a;
            for (unsigned j=0;j<length;++j) b[distance+j]=b[j];
            copyMatch(a.data()+distance,distance,length);
            assert(a==b);
        }
    // A compact artificial Huffman table exercises literal, match, end,
    // extra bits, and rollback without requiring guest pointers.
    Code lens[4]={{0,2,'A'},{16,2,3},{96,2,0},{64,2,0}};
    Code dists[2]={{16,1,1},{16,1,2}};
    std::uint8_t in[16]={0x44}; // A, len3/dist1, end: 00 01 0 10
    std::uint8_t out[512]{};
    auto r=run({in,sizeof(in),0,0},out,sizeof(out),0,
        reinterpret_cast<const std::uint8_t*>(lens),2,
        reinterpret_cast<const std::uint8_t*>(dists),1,32768);
    assert(r.stop==Stop::end && r.produced==4 && std::memcmp(out,"AAAA",4)==0);
    std::uint8_t invalid[16]={1}; // match without history
    r=run({invalid,sizeof(invalid),0,0},out,sizeof(out),0,
        reinterpret_cast<const std::uint8_t*>(lens),2,
        reinterpret_cast<const std::uint8_t*>(dists),1,32768);
    assert(r.stop==Stop::fallback && r.produced==0 && r.cursor.input==invalid && r.cursor.bits==0);
    std::puts("V35: 131072 overlapping-copy cases and decode/rollback checks passed");
}
''')
    print("V35 renderer: 4096 exact uniform snapshots, bounded 2 MiB CPU shadow per frame, exact completed-spare upload trim")

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="host": host()
    elif len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: streaming.py host | renderer SOURCE_ROOT")
