#!/usr/bin/env python3
"""V38: guarded shader work elimination, exact sparse geometry and local dispatch."""
import argparse
from pathlib import Path
import shutil
import re

HERE = Path(__file__).resolve().parent

def edit(path, old, new, count=1):
    source = path.read_text()
    actual = source.count(old)
    if actual != count:
        raise RuntimeError(f"{path}: expected {count}, found {actual}: {old[:120]}")
    path.write_text(source.replace(old, new))

def renderer(root):
    shutil.copyfile(HERE / "work.hpp", root / "src/v38_work.hpp")
    p = root / "include/m2vk.hpp"
    edit(p, '    bool flushOcclusionQueries = false;', '    bool flushOcclusionQueries = false;\n    bool maskedFragmentOmission = false;\n    bool sparseInteriorGeometry = false;')
    p = root / "src/renderer.cpp"
    edit(p, '#include "v37_uniform_delta.hpp"', '#include "v37_uniform_delta.hpp"\n#include "v38_work.hpp"')
    edit(p, '''    if (work::pureDepthFragmentOmission(colorAttachments, state.alphaCompare == VK_COMPARE_OP_ALWAYS,''',
            '''    if (work::maskedFragmentCanBeOmitted(options.maskedFragmentOmission,
            writableColors(state, colorAttachments),
            state.alphaCompare == VK_COMPARE_OP_ALWAYS, pixel.affectsDepthOrCoverage()))
        return false;
    if (work::pureDepthFragmentOmission(colorAttachments, state.alphaCompare == VK_COMPARE_OP_ALWAYS,''')
    edit(p, '''                auto first = range.first, end = range.end;
                if (shadowed && end - first > 128 * 1024 && end - first <= 1024 * 1024) {''',
            '''                auto first = range.first, end = range.end;
                // The enclosing branch guarantees cached CPU shadow or host-cached
                // geometry. Do not select work from write-combined memory.
                if (vk.options.sparseInteriorGeometry &&
                    work::likelySparseGeometry(old, incoming, first, end)) {
                    std::size_t changed = 0;
                    work::changedGeometryBlocks(old, incoming, first, end,
                        [&](std::size_t a, std::size_t b) {
                            trimmed.add(a, b);
                            changed += b - a;
                        });
                    vk.counters.unchangedGeometryBytes += end - first - changed;
                    continue;
                }
                if (shadowed && end - first > 128 * 1024 && end - first <= 1024 * 1024) {''')
    p = root / "bridge.cpp"
    edit(p, '''            o.dynamicRasterDepth = !gameMarker("mafia2-vulkan-static-state.enable");''',
            '''            o.maskedFragmentOmission = !gameMarker("mafia2-vulkan-v38-reference-fragment.enable");
            o.sparseInteriorGeometry = !gameMarker("mafia2-vulkan-v38-reference-geometry.enable");
            o.dynamicRasterDepth = !gameMarker("mafia2-vulkan-static-state.enable");''')
    edit(p, 'Mafia2 Vulkan V37 RegisterWork', 'Mafia2 Vulkan V38 GeometryDepth', 2)
    p = root / "tests/smoke.cpp"
    edit(p, 'void verifyPresentationGeometry() {', (HERE / "masked_test.inc").read_text() + '\nvoid verifyPresentationGeometry() {')
    edit(p, '    verifyCoverageShaders(options.validation);', '    verifyCoverageShaders(options.validation);\n    verifyMaskedFragmentOmission(layout, options.validation);')

def host(root):
    p = root / "src/native/runtime.cpp"
    # The lookup maps immutable function addresses after initialization.
    # A private 32 KiB L1 avoids cache-line bouncing between guest workers;
    # the existing shared secondary and exact hash remain unchanged.
    edit(p, '    static uint64_t hot[4096];', '    static thread_local uint64_t hot[4096];')
    edit(p, '__atomic_load_n(&hot[hi], __ATOMIC_RELAXED)', 'hot[hi]')
    source = p.read_text()
    source, count = re.subn(r'__atomic_store_n\(&hot\[hi\], ([^;\n]+), __ATOMIC_RELAXED\);', r'hot[hi] = \1;', source)
    if count != 3:
        raise RuntimeError(f"{p}: expected 3 primary cache stores, found {count}")
    p.write_text(source)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("renderer", "host"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    globals()[args.component](args.root)
    print(f"V38 {args.component} applied")
