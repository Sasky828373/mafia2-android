#!/usr/bin/env python3
"""V105: full-quality defaults, exact descriptor/query locality and shader cache capacity."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"V105 {p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/m2_imports.cpp"
    # Explicit INI settings still win. Restore full quality on fresh configs.
    edit(p,'native::SettingInt("game_detail", 0)','native::SettingInt("game_detail", 2)',2)
    p=root/"src/native/d3d9.cpp"
    edit(p,'SettingInt("texture_skip_mips", 2)','SettingInt("texture_skip_mips", 0)')
    shutil.copyfile(HERE/"query.hpp",p.parent/"v105_query.hpp")
    edit(p,'#include "v37_query_cache.hpp"','#include "v37_query_cache.hpp"\n#include "v105_query.hpp"')
    edit(p,'m2vk::work::QueryStateHot<QueryState> hot;','m2vk::work::QueryStateHotV105<QueryState> hot;')
    print("V105: high graphics defaults, original mips, exact 32-slot query cache")
def renderer(root):
    p=root/"src/renderer.cpp"
    # Preserve the full-key checks and all existing lifetime invalidation.
    # Increase the material working set, without changing Vulkan binds.
    edit(p,'work::HotMaterialSets<DescriptorKey,CachedDescriptor> hotDescriptors;',
           'work::HotMaterialSets<DescriptorKey,CachedDescriptor,256> hotDescriptors;')
    edit(p,'work::HotUniformSets<VkDescriptorSet> hotUniformSets;',
           'work::HotUniformSets<VkDescriptorSet,256> hotUniformSets;')
    p=root/"src/v43_shader_cache.hpp"
    # Existing file format, validation, checksums and optimizer profile stay.
    # A larger bound admits more shaders on future runs if the cache fills.
    edit(p,'Limit=8*1024*1024, MaxWords=128*1024','Limit=16*1024*1024, MaxWords=128*1024')
    edit(root/"bridge.cpp","Mafia2 Vulkan V104 DispatchCPU","Mafia2 Vulkan V105 FullQuality",2)
    print("V105: larger exact descriptor working sets and bounded shader disk cache")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
