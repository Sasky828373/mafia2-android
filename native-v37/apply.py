#!/usr/bin/env python3
"""V37 changes on top of the exact V36 renderer and host."""
import argparse
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent

def edit(path, old, new, count=1):
    source = path.read_text()
    actual = source.count(old)
    if actual != count:
        raise RuntimeError(f"{path}: expected {count}, found {actual}: {old[:120]}")
    path.write_text(source.replace(old, new))

def renderer(root):
    p = root / "src/renderer.cpp"
    shutil.copyfile(HERE / "uniform_delta.hpp", root / "src/v37_uniform_delta.hpp")
    edit(p, '#include "v36_uniform_delta.hpp"', '#include "v37_uniform_delta.hpp"')
    edit(p, 'work::uploadRegisterDelta(', 'work::uploadRegisterDeltaV37(')
    p = root / "bridge.cpp"
    edit(p, '''        const auto submitted = renderer->frameNumber();
        const bool submittedQuery = query && query->pending > query->unsubmitted;
        if (!submittedQuery && renderer->completedFrameNumber() >= submitted)''', '''        const bool submittedQuery = query && query->pending > query->unsubmitted;
        // A query with only recorded segments cannot become ready by polling
        // earlier, unrelated frames. The caller still handles required submits.
        if (query && !submittedQuery)
            return;
        const auto submitted = renderer->frameNumber();
        if (!submittedQuery && renderer->completedFrameNumber() >= submitted)''')
    edit(p, 'Mafia2 Vulkan V36 QueryWork', 'Mafia2 Vulkan V37 RegisterWork', 2)

def host(root):
    p = root / "src/native/d3d9.cpp"
    shutil.copyfile(HERE / "query_cache.hpp", root / "src/native/v37_query_cache.hpp")
    edit(p, '#include "win.h"', '#include "win.h"\n#include "v37_query_cache.hpp"')
    edit(p, 'g_queries[guest]', 'QueryStateFor(guest)', 4)
    edit(p, 'std::unordered_map<uint32_t, QueryState> g_queries;', '''std::unordered_map<uint32_t, QueryState> g_queries;
static uint64_t g_query_generation = 0;
static QueryState& QueryStateFor(uint32_t guest) {
    // All callers already hold g_query_mutex.
    static thread_local m2vk::work::QueryStateHot<QueryState> hot;
    return hot.get(g_queries, g_query_generation, guest);
}''')
    edit(p, '    g_queries.erase(guest);', '''    if (g_queries.erase(guest))
        ++g_query_generation;''')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("renderer", "host"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    globals()[args.component](args.root)
    print(f"V37 {args.component}: exact hot-query and register work applied")
