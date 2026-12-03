#!/usr/bin/env python3
"""V90: optional guarded shadow-map draw suppression."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
GATE=r'''
// Optional, visually lossy mode. Do not confuse shadow maps with the
// R32F scene depth prepass or the 32x32 occlusion target.
static bool V90ShadowOff() {
#ifdef __ANDROID__
    static const bool off = [] {
        if (Setting("shadow_render", "1") != "0") return false;
        if (FILE* f = fopen("mafia2-gfx-reference.enable", "rb")) {
            fclose(f);
            return false;
        }
        return true;
    }();
    return off;
#else
    return false;
#endif
}
static m2v90::ShadowGate g_v90_shadow;
static bool V90MatchShadowTarget(IDirect3DDevice9* dev) {
    D3DSURFACE_DESC depth{}, color{};
    IDirect3DSurface9* ds=nullptr;
    auto hr=dev->GetDepthStencilSurface(&ds);
    const bool depthOK=SUCCEEDED(hr) && ds && SUCCEEDED(ds->GetDesc(&depth));
    if(ds)ds->Release();
    if(!depthOK || depth.Format!=D3DFMT_D16 || depth.Width<512 ||
        depth.Width!=g_ds_desc.Width || depth.Height!=g_ds_desc.Height ||
        depth.MultiSampleType!=D3DMULTISAMPLE_NONE)return false;
    IDirect3DSurface9* rt=nullptr;
    hr=dev->GetRenderTarget(0,&rt);
    const bool colorOK=SUCCEEDED(hr) && rt && SUCCEEDED(rt->GetDesc(&color));
    if(rt)rt->Release();
    // Require the native NULL dummy covering the complete shadow map.
    if(!colorOK || color.Format!=D3DFORMAT(MAKEFOURCC('N','U','L','L')) ||
        color.Width!=depth.Width || color.Height!=depth.Height)return false;
    for(DWORD i=1;i<4;++i) {
        IDirect3DSurface9* other=nullptr;
        dev->GetRenderTarget(i,&other);
        if(other){other->Release();return false;}
    }
    D3DVIEWPORT9 vp{};
    return SUCCEEDED(dev->GetViewport(&vp)) &&
        m2v90::fullViewport(vp.X,vp.Y,vp.Width,vp.Height,depth.Width,depth.Height);
}
static void V90RecordShadowClear(IDirect3DDevice9* dev,DWORD count,DWORD flags,float z,HRESULT hr) {
    g_v90_shadow.reset();
    if(!V90ShadowOff() || !g_rt_is_shadow || FAILED(hr) ||
        count || !(flags&D3DCLEAR_ZBUFFER) || z!=1.0f)return;
    g_v90_shadow.record(true,true,true,true,true,V90MatchShadowTarget(dev));
}
'''
def host(root):
    p=root/"src/native/d3d9.cpp"
    shutil.copyfile(HERE/"shadow_gate.hpp",p.parent/"v90_shadow_gate.hpp")
    edit(p,'#include "v37_query_cache.hpp"','#include "v37_query_cache.hpp"\n#include "v90_shadow_gate.hpp"')
    edit(p,"// The derived pass flags, from colour target 0 and the depth buffer (set in either order by the engine).",
           GATE+"\n// The derived pass flags, from colour target 0 and the depth buffer (set in either order by the engine).")
    edit(p,"void RtTrack(uint32_t index, IDirect3DSurface9* s) {",
           "void RtTrack(uint32_t index, IDirect3DSurface9* s) {\n    g_v90_shadow.reset();")
    edit(p,"void DsTrack(IDirect3DSurface9* s) {",
           "void DsTrack(IDirect3DSurface9* s) {\n    g_v90_shadow.reset();")
    edit(p,"void EnvFrameReset() {","void EnvFrameReset() {\n    g_v90_shadow.reset();")
    edit(p,"int ShadowFarEvery() {","int ShadowFarEvery() {\n    if (V90ShadowOff()) return 1;")
    edit(p,"bool RtSkip(uint32_t prims) {","""bool RtSkip(uint32_t prims) {
    if (g_rt_is_shadow && g_v90_shadow.skip(V90ShadowOff(),true)) {
        if (PerfStatsOn()) g_shadow_skipped.fetch_add(1,std::memory_order_relaxed);
        return true;
    }""")
    edit(p,"bool ClearSkip() { return g_rt_env_skip || (g_rt_is_shadow && g_ds_shadow_skip); }",
           """bool ClearSkip() {
    if (g_rt_is_shadow && V90ShadowOff()) return false;
    return g_rt_env_skip || (g_rt_is_shadow && g_ds_shadow_skip);
}""")
    p=root/"src/native/d3d9_gen.inc"
    edit(p,"static void h_IDirect3DDevice9_Reset(Ctx* c) { Manual_IDirect3DDevice9_Reset(c); }",
           "static void h_IDirect3DDevice9_Reset(Ctx* c) { g_v90_shadow.reset(); Manual_IDirect3DDevice9_Reset(c); }")
    edit(p,'''static void h_IDirect3DDevice9_Clear(Ctx* c) { if (ClearSkip()) { Return(c, 0, 7); return; } auto r = Host<IDirect3DDevice9>(Arg(c, 0))->Clear((DWORD)Arg(c, 1), reinterpret_cast<const D3DRECT *>(Ptr<void>(Arg(c, 2))), (DWORD)Arg(c, 3), (D3DCOLOR)Arg(c, 4), ArgF(c, 5), (DWORD)Arg(c, 6));  Return(c, (uint32_t)r, 7); }''',
         '''static void h_IDirect3DDevice9_Clear(Ctx* c) {
    g_v90_shadow.reset();
    if (ClearSkip()) { Return(c, 0, 7); return; }
    auto* dev=Host<IDirect3DDevice9>(Arg(c, 0));
    const auto count=(DWORD)Arg(c, 1), flags=(DWORD)Arg(c, 3);
    const float z=ArgF(c, 5);
    auto r=dev->Clear(count,reinterpret_cast<const D3DRECT *>(Ptr<void>(Arg(c, 2))),flags,(D3DCOLOR)Arg(c, 4),z,(DWORD)Arg(c, 6));
    if (g_rt_is_shadow && V90ShadowOff()) V90RecordShadowClear(dev,count,flags,z,r);
    Return(c,(uint32_t)r,7);
}''')
    print("V90 host: optional verified-clear shadow-map suppression; ordinary depth and occlusion paths retained")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V89 DepthBandwidth","Mafia2 Vulkan V90 ShadowOption",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
