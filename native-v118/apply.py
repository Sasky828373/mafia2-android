#!/usr/bin/env python3
import argparse
from pathlib import Path
import shutil
import re
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V118 expected {n}, found {s.count(a)}: {a[:100]}")
    return s.replace(a,b)
def host(root):
    p=root/"src/native/d3d9.cpp"
    s=p.read_text()
    old='''static uint64_t g_query_generation = 0;
static QueryState& QueryStateFor(uint32_t guest) {
    // All callers already hold g_query_mutex.
    static thread_local m2vk::work::QueryStateHotV105<QueryState> hot;
    return hot.get(g_queries, g_query_generation, guest);
}'''
    new='''static m2v118::QueryCache<QueryState> g_v118_query_cache;
static QueryState& QueryStateFor(uint32_t guest) {
    // All callers already hold g_query_mutex.
    return g_v118_query_cache.get(g_queries,guest);
}'''
    s=edit(s,old,new)
    s=edit(s,'''    if (g_queries.erase(guest))
        ++g_query_generation;''','''    g_v118_query_cache.forget(guest);
    g_queries.erase(guest);''')
    # Fail closed if a subsequent patch adds an unreviewed mutation.
    uses=re.findall(r'\bg_queries\b[^\n]*',s)
    allowed=("g_queries;","g_queries,guest);","g_queries.find(guest);",
             "g_queries.end())g_v91_queries.set(it->second.activeForShadowGuard,false);",
             "g_queries.erase(guest);")
    if len(uses)!=len(allowed) or set(uses)!=set(allowed):
        raise RuntimeError(f"V118 unexpected query backing map uses: {uses}")
    shutil.copyfile(HERE/"query_cache.hpp",p.parent/"v118_query_cache.hpp")
    p.write_text('#include "v118_query_cache.hpp"\n'+s)
    print("V118: shared exact query cache; unrelated query deletion retains cached nodes")
def renderer(root):
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V117 QuietProduction","Mafia2 Vulkan V118 QuietQuery",2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
