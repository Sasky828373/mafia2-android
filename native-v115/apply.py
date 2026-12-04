#!/usr/bin/env python3
"""V115: capacity-aware descriptor allocation with compatibility fallback."""
import argparse
from pathlib import Path
import shutil
import re
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V115 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    # Audit all allocation/free paths; a future new path must update accounting.
    if len(re.findall(r'\bAllocateDescriptorSets\s*\(',s))!=2 or len(re.findall(r'\bFreeDescriptorSets\s*\(',s))!=5:
        raise RuntimeError("V115 unexpected descriptor allocation/free paths")
    if re.search(r'\bResetDescriptorPool\s*\(',s):
        raise RuntimeError("V115 unexpected descriptor reset")
    for anchor in (
        'bindings[count++] = {0, VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, 1, VK_SHADER_STAGE_VERTEX_BIT, nullptr};',
        'bindings[count++] = {1, VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, 1, VK_SHADER_STAGE_FRAGMENT_BIT, nullptr};',
        'bindings[count++] = {index, VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 1, stage, nullptr};',
        'program.descriptors[set] = descriptorLayout(set, stage.samplers);'):
        if s.count(anchor)!=1:raise RuntimeError("V115 layout accounting changed: "+anchor)
    s=edit(s,'''    std::uint64_t serial = 0;
};

struct ImageCopySnapshot''','''    std::uint64_t serial = 0;
    std::size_t poolIndex = 0;
    m2v115::Cost cost{};
};

struct ImageCopySnapshot''')
    s=edit(s,'    std::vector<VkDescriptorPool> descriptorPools;','''    struct DescriptorPoolState {
        VkDescriptorPool handle = VK_NULL_HANDLE;
        m2v115::Cost used{};
    };
    std::vector<DescriptorPoolState> descriptorPools;''')
    s=edit(s,'    CachedDescriptor allocateSet(VkDescriptorSetLayout layout);','''    CachedDescriptor allocateSet(VkDescriptorSetLayout layout,m2v115::Cost cost);
    VkResult releaseDescriptorBatch(std::size_t index,std::uint32_t count,const CachedDescriptor* descriptors);''')
    s=edit(s,'''    for (auto pool : descriptorPools)
        DestroyDescriptorPool(device, pool, nullptr);''','''    for (const auto& pool : descriptorPools)
        DestroyDescriptorPool(device, pool.handle, nullptr);''')
    s=edit(s,'CachedDescriptor Renderer::Impl::allocateSet(VkDescriptorSetLayout layout) {','CachedDescriptor Renderer::Impl::allocateSet(VkDescriptorSetLayout layout,m2v115::Cost cost) {')
    s=edit(s,'''    for (auto pool = descriptorPools.rbegin(); pool != descriptorPools.rend(); ++pool) {
        alloc.descriptorPool = *pool;
        const auto status = AllocateDescriptorSets(device, &alloc, &result.set);
        if (status == VK_SUCCESS) {
            result.pool = *pool;
            return result;
        }
        if (status != VK_ERROR_OUT_OF_POOL_MEMORY && status != VK_ERROR_FRAGMENTED_POOL)
            check(status, "vkAllocateDescriptorSets");
    }''','''    result.cost=cost;
    if(m2v115::choose(descriptorPools,cost,[&](std::size_t index){
        auto& pool=descriptorPools[index];
        alloc.descriptorPool=pool.handle;
        const auto status=AllocateDescriptorSets(device,&alloc,&result.set);
        if(status==VK_SUCCESS){
            pool.used.add(cost);
            result.pool=pool.handle;
            result.poolIndex=index;
            return true;
        }
        if(status!=VK_ERROR_OUT_OF_POOL_MEMORY && status!=VK_ERROR_FRAGMENTED_POOL)
            check(status,"vkAllocateDescriptorSets");
        return false;
    }))return result;''')
    s=edit(s,'{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 8192}', '{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, static_cast<std::uint32_t>(m2v115::limits.samplers)}')
    s=edit(s,'{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, 2048}', '{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, static_cast<std::uint32_t>(m2v115::limits.uniforms)}')
    s=edit(s,'    ci.maxSets = 2048;', '    ci.maxSets = static_cast<std::uint32_t>(m2v115::limits.sets);')
    s=edit(s,'        descriptorPools.push_back(result.pool);','        descriptorPools.push_back({result.pool,{}});')
    s=edit(s,'''    check(AllocateDescriptorSets(device, &alloc, &result.set), "vkAllocateDescriptorSets (new pool)");
    return result;
}''','''    check(AllocateDescriptorSets(device, &alloc, &result.set), "vkAllocateDescriptorSets (new pool)");
    result.poolIndex=descriptorPools.size()-1;
    descriptorPools.back().used.add(cost);
    return result;
}

VkResult Renderer::Impl::releaseDescriptorBatch(std::size_t index,std::uint32_t count,const CachedDescriptor* descriptors) {
    auto& pool=descriptorPools.at(index);
    std::array<VkDescriptorSet,32> sets{};
    m2v115::Cost released{};
    require(count && count<=sets.size(),"Invalid descriptor release batch");
    for(std::uint32_t i=0;i<count;++i){
        require(descriptors[i].poolIndex==index && descriptors[i].pool==pool.handle,"Descriptor pool accounting mismatch");
        sets[i]=descriptors[i].set;
        released.add(descriptors[i].cost);
    }
    require(pool.used.contains(released),"Descriptor pool accounting underflow");
    const auto status=FreeDescriptorSets(device,pool.handle,count,sets.data());
    if(status==VK_SUCCESS)pool.used.remove(released);
    return status;
}''')
    s=edit(s,'''m2v114::DescriptorBatch<VkDescriptorPool,VkDescriptorSet> retiredBatch;
    const auto releaseRetired=[&](VkDescriptorPool pool,std::uint32_t count,const VkDescriptorSet* sets) {
        check(FreeDescriptorSets(device,pool,count,sets),"vkFreeDescriptorSets");
    };''','''m2v114::DescriptorBatch<std::size_t,CachedDescriptor> retiredBatch;
    const auto releaseRetired=[&](std::size_t pool,std::uint32_t count,const CachedDescriptor* sets) {
        check(releaseDescriptorBatch(pool,count,sets),"vkFreeDescriptorSets");
    };''')
    s=edit(s,'retiredBatch.add(descriptor.pool,descriptor.set,releaseRetired);','retiredBatch.add(descriptor.poolIndex,descriptor,releaseRetired);')
    s=edit(s,'''m2v114::DescriptorBatch<VkDescriptorPool,VkDescriptorSet> pageBatch;
    const auto releasePageSets=[&](VkDescriptorPool pool,std::uint32_t count,const VkDescriptorSet* sets) {
        check(FreeDescriptorSets(device,pool,count,sets),"vkFreeDescriptorSets (upload page)");
    };''','''m2v114::DescriptorBatch<std::size_t,CachedDescriptor> pageBatch;
    const auto releasePageSets=[&](std::size_t pool,std::uint32_t count,const CachedDescriptor* sets) {
        check(releaseDescriptorBatch(pool,count,sets),"vkFreeDescriptorSets (upload page)");
    };''')
    s=edit(s,'pageBatch.add(d.pool,d.set,releasePageSets);','pageBatch.add(d.poolIndex,d,releasePageSets);')
    s=edit(s,'check(FreeDescriptorSets(device, descriptor.pool, 1, &descriptor.set), "vkFreeDescriptorSets");','check(releaseDescriptorBatch(descriptor.poolIndex,1,&descriptor), "vkFreeDescriptorSets");')
    s=edit(s,'FreeDescriptorSets(device, entry.pool, 1, &entry.set);','releaseDescriptorBatch(entry.poolIndex,1,&entry);',2)
    s=edit(s,'allocateSet(program.descriptors[set])','allocateSet(program.descriptors[set],m2v115::texture(static_cast<unsigned>(__builtin_popcount(stageCode.samplers))))')
    s=edit(s,'allocateSet(program.descriptors[UniformSet])','allocateSet(program.descriptors[UniformSet],m2v115::uniform())')
    if len(re.findall(r'\bFreeDescriptorSets\s*\(',s))!=1:
        raise RuntimeError("V115 unaccounted descriptor release")
    shutil.copyfile(HERE/"pool_budget.hpp",p.parent/"v115_pool_budget.hpp")
    p.write_text('#include "v115_pool_budget.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V114 DescriptorAudit","Mafia2 Vulkan V115 PoolBudget",2))
    print("V115: capacity-prioritized Vulkan allocation; exact accounting and compatible overcapacity fallback")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
