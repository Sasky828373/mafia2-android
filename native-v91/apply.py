#!/usr/bin/env python3
"""V91: reduce engine-side shadow workload in opt-in mode; protect visibility queries."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/d3d9.cpp"
    shutil.copyfile(HERE/"query_guard.hpp",p.parent/"v91_query_guard.hpp")
    edit(p,'#include "v90_shadow_gate.hpp"','#include "v90_shadow_gate.hpp"\n#include "v91_query_guard.hpp"')
    edit(p,"struct QueryState {\n    bool faked = false;",
           """static bool V90ShadowOff();
static m2v91::QueryGuard g_v91_queries;
struct QueryState {
    bool activeForShadowGuard = false;
    bool faked = false;""")
    edit(p,"    if (g_queries.erase(guest))\n        ++g_query_generation;",
           """    if (g_v91_queries.busy()) {
        auto it=g_queries.find(guest);
        if(it!=g_queries.end())g_v91_queries.set(it->second.activeForShadowGuard,false);
    }
    if (g_queries.erase(guest))
        ++g_query_generation;""")
    edit(p,"    auto& state = QueryStateFor(guest);\n    state.miss_frame = ~0ull;",
           """    auto& state = QueryStateFor(guest);
    if (V90ShadowOff()) {
        if(flags & D3DISSUE_BEGIN)g_v91_queries.set(state.activeForShadowGuard,true);
        else if(flags & D3DISSUE_END)g_v91_queries.set(state.activeForShadowGuard,false);
    }
    state.miss_frame = ~0ull;""")
    edit(p,"""    if (g_rt_is_shadow && g_v90_shadow.skip(V90ShadowOff(),true)) {
        if (PerfStatsOn()) g_shadow_skipped.fetch_add(1,std::memory_order_relaxed);
        return true;
    }""",
           """    if (g_rt_is_shadow && V90ShadowOff()) {
        // A draw contributing to a real visibility query must execute.
        // Once it executes, the clear-only proof cannot be reused.
        if (g_v91_queries.busy()) {
            g_v90_shadow.reset();
            return false;
        }
        if(g_v90_shadow.skip(true,true)) {
            if (PerfStatsOn()) g_shadow_skipped.fetch_add(1,std::memory_order_relaxed);
            return true;
        }
    }""")
    edit(p,"        case kAbShadows: if (g_rt_is_shadow) return true; break;",
           "        case kAbShadows: if (g_rt_is_shadow && !V90ShadowOff()) return true; break;")
    p=root/"src/native/m2_imports.cpp"
    edit(p,'extern "C" void Hook_SetShadowQuality(Ctx* c) { ForceVideoOption(c, "game_shadows", {0, 1, 2}, "shadow quality"); }',
           '''extern "C" void Hook_SetShadowQuality(Ctx* c) {
#ifdef __ANDROID__
    static const bool shadowOff = [] {
        if(native::Setting("shadow_render","1")!="0")return false;
        if(auto* f=std::fopen("mafia2-gfx-reference.enable","rb")) {
            std::fclose(f);
            return false;
        }
        return true;
    }();
    if(shadowOff) {
        // Lowest verified engine quality; do not invent an unsupported
        // enum value for a completely disabled shadow renderer.
        W32(c->esp+4,0u);
        return;
    }
#endif
    ForceVideoOption(c,"game_shadows",{0,1,2},"shadow quality");
}''')
    print("V91 host: lowest engine shadow quality in opt-in mode; active query guard")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V90 ShadowOption","Mafia2 Vulkan V91 ShadowWork",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
