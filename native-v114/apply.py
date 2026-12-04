#!/usr/bin/env python3
"""V114: batch completed descriptor releases without changing GPU lifetime."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(s,old,new,n=1):
    if s.count(old)!=n:
        raise RuntimeError(f"V114 expected {n}, found {s.count(old)}: {old[:120]}")
    return s.replace(old,new)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    s=edit(s,'''    retiredDescriptors.erase(std::remove_if(retiredDescriptors.begin(), retiredDescriptors.end(),
        [this](const auto& descriptor) {
            if (descriptor.serial > completed)
                return false;
            check(FreeDescriptorSets(device, descriptor.pool, 1, &descriptor.set),
                  "vkFreeDescriptorSets");
            return true;
        }), retiredDescriptors.end());''','''    m2v114::DescriptorBatch<VkDescriptorPool,VkDescriptorSet> retiredBatch;
    const auto releaseRetired=[&](VkDescriptorPool pool,std::uint32_t count,const VkDescriptorSet* sets) {
        check(FreeDescriptorSets(device,pool,count,sets),"vkFreeDescriptorSets");
    };
    retiredDescriptors.erase(std::remove_if(retiredDescriptors.begin(), retiredDescriptors.end(),
        [&](const auto& descriptor) {
            if (descriptor.serial > completed)
                return false;
            retiredBatch.add(descriptor.pool,descriptor.set,releaseRetired);
            return true;
        }), retiredDescriptors.end());
    retiredBatch.flush(releaseRetired);''')
    s=edit(s,'''    frame.hotUniformSets.forgetPage(index);
    for (auto it = frame.uniformDescriptors.begin();''','''    frame.hotUniformSets.forgetPage(index);
    m2v114::DescriptorBatch<VkDescriptorPool,VkDescriptorSet> pageBatch;
    const auto releasePageSets=[&](VkDescriptorPool pool,std::uint32_t count,const VkDescriptorSet* sets) {
        check(FreeDescriptorSets(device,pool,count,sets),"vkFreeDescriptorSets (upload page)");
    };
    for (auto it = frame.uniformDescriptors.begin();''')
    s=edit(s,'''        check(FreeDescriptorSets(device, d.pool, 1, &d.set), "vkFreeDescriptorSets (upload page)");
        it = frame.uniformDescriptors.erase(it);
    }
    auto& page = frame.uploads[index];''','''        pageBatch.add(d.pool,d.set,releasePageSets);
        it = frame.uniformDescriptors.erase(it);
    }
    pageBatch.flush(releasePageSets);
    auto& page = frame.uploads[index];''')
    shutil.copyfile(HERE/"descriptor_batch.hpp",p.parent/"v114_descriptor_batch.hpp")
    p.write_text('#include "v114_descriptor_batch.hpp"\n'+s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V113 SourceAudit","Mafia2 Vulkan V114 DescriptorAudit",2))
    print("V114: batch retired and upload-page descriptor frees; same completion gate and pool ownership")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
