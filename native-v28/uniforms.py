#!/usr/bin/env python3
"""V28: exact uniform-content reuse and reduction of repeated packing."""
from pathlib import Path
import sys
def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

def renderer(root):
    root=Path(root)
    # Revision stamps are not content hashes: equal integer and boolean
    # constants written again in a later draw should be eligible for reuse.
    p=root/"include/m2vk.hpp"
    edit(p,'''    std::array<std::uint64_t, SmallBankCount> ints{}, bools{};''','''    std::array<std::uint64_t, SmallBankCount> ints{}, bools{};
    std::array<std::uint64_t, SmallBankCount> intValues{}, boolValues{};''')
    p=root/"bridge.cpp"
    edit(p,'''                std::memcpy(target, source, Width * sizeof(T));
            }
            registerRevisions[registerIndex] = revision;''','''                if constexpr (Width == 4) {
                    std::array<std::uint64_t, 2> raw{};
                    std::memcpy(raw.data(), source, sizeof(raw));
                    blocks.intValues[registerIndex] =
                        (raw[0] * 0x9e3779b185ebca87ull) ^ (raw[1] * 0xc2b2ae3d27d4eb4full);
                } else {
                    std::uint32_t raw = 0;
                    std::memcpy(&raw, source, sizeof(raw));
                    blocks.boolValues[registerIndex] = raw != 0;
                }
                std::memcpy(target, source, Width * sizeof(T));
            }
            registerRevisions[registerIndex] = revision;''')
    p=root/"src/shader.cpp"
    edit(p,'''        mix(blocks.ints[__builtin_ctz(bits)]);
    for (auto bits = stage.boolRegisters; bits; bits &= bits - 1)
        mix(blocks.bools[__builtin_ctz(bits)]);''','''        mix(blocks.intValues[__builtin_ctz(bits)]);
    for (auto bits = stage.boolRegisters; bits; bits &= bits - 1)
        mix(blocks.boolValues[__builtin_ctz(bits)]);''')
    p=root/"src/renderer.cpp"
    edit(p,'''    std::array<UniformSnapshot, 1024> uniformSnapshots{};''','''    std::array<UniformSnapshot, 2048> uniformSnapshots{};''')
    edit(p,'''registers.blocks && registers.revision && code.floatBlocks && code.uniformBytes >= 128 &&''','''registers.blocks && registers.revision &&
        (code.floatBlocks || code.intRegisters || code.boolRegisters) && code.uniformBytes >= 16 &&''')
    # A persistent slot is immutable throughout its recording epoch. Put
    # it in the same-frame snapshot index too, so interleaved draw streams
    # can find it without a second persistent-cache search.
    edit(p,'''            } else if (frame.uploads[candidate.page].buffer.hostCached) {
                previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped);
            }
            if (previous && uniformsMatch(code, registers, previous)) {''','''            } else if (candidate.page == 0 && !frame.crossFrameUniformShadow.empty() &&
                       candidate.offset >= frame.uniformCacheBase &&
                       candidate.offset - frame.uniformCacheBase <= frame.crossFrameUniformShadow.size() &&
                       code.uniformBytes <= frame.crossFrameUniformShadow.size() -
                           (candidate.offset - frame.uniformCacheBase)) {
                previous = frame.crossFrameUniformShadow.data() + candidate.offset - frame.uniformCacheBase;
            } else if (frame.uploads[candidate.page].buffer.hostCached) {
                previous = static_cast<const std::uint8_t*>(frame.uploads[candidate.page].buffer.mapped) + candidate.offset;
            }
            if (previous && uniformsMatch(code, registers, previous)) {''')
    edit(p,'''                previous = frame.uniformSnapshotShadow.data() + candidate.shadowOffset;''','''                previous = frame.uniformSnapshotShadow.data() + candidate.shadowOffset;''')
    edit(p,'''        if (reuseUniformData(layout, code, registers, fingerprint, result)) {
            if (counters.uniformBytesReused != reusedBytes)''','''        if (reuseUniformData(layout, code, registers, fingerprint, result)) {
            if (!frame.crossFrameUniformShadow.empty() || frame.uploads[result.page].buffer.hostCached)
                *cached = {&layout, frame.uploadEpoch, fingerprint, result.offset, result.page, UINT32_MAX};
            if (counters.uniformBytesReused != reusedBytes)''')
    # Shorten the cache's adaptive cooldown without turning it off:
    # dynamic data can become reusable on the next frame as the scene changes.
    edit(p,"layout.probeAfterFrame = counters.frames + 4;","layout.probeAfterFrame = counters.frames + 1;",2)
    p=root/"bridge.cpp"
    edit(p,"Mafia2 Vulkan V27 MeasuredDispatch","Mafia2 Vulkan V28 UniformReuse",2)
    print("V28: content-addressed int/bool and small uniforms, immutable persistent snapshots, 2048 snapshot slots")
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="renderer": renderer(sys.argv[2])
    else: raise SystemExit("usage: uniforms.py renderer SOURCE_ROOT")
