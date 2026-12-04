#!/usr/bin/env python3
"""V49 opt-in graphics diagnosis, no extra work during normal rendering."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/vulkan_driver.cpp"
    edit(p,'''void SelectVulkanDriver() {
    const std::string mode = Setting("vulkan_driver", "auto");''','''void SelectVulkanDriver() {
    // Separate comparisons, applied before either driver probe or loader.
    if (access("mafia2-gfx-sysmem.enable", F_OK)==0) {
        setenv("TU_DEBUG","sysmem,noubwc",1);
        Log("V49 graphics comparison: Turnip sysmem,noubwc requested");
    } else if (access("mafia2-gfx-sysmem-only.enable", F_OK)==0) {
        setenv("TU_DEBUG","sysmem",1);
        Log("V49 graphics comparison: Turnip sysmem only requested");
    } else if (access("mafia2-gfx-noubwc.enable", F_OK)==0) {
        setenv("TU_DEBUG","noubwc",1);
        Log("V49 graphics comparison: Turnip noubwc requested");
    }
    const std::string mode = Setting("vulkan_driver", "auto");''')
    # Device-confirmed workaround: the Adreno840v2 sysmem-only test
    # removed flicker and stutter. Do not disable lossless compression.
    # Explicit TU_DEBUG, diagnostic markers and the GMEM opt-out win.
    edit(p,'''        const char* debug = getenv("TU_DEBUG");''','''        if (model == "Adreno840v2" &&
            access("mafia2-gfx-allow-gmem.enable", F_OK) != 0 &&
            !getenv("TU_DEBUG")) {
            setenv("TU_DEBUG", "sysmem", 0);
        }
        const char* debug = getenv("TU_DEBUG");''')
def renderer(root):
    p=root/"include/m2vk.hpp"
    edit(p,"    bool exactRepeatedClears = true;","    bool exactRepeatedClears = true;\n    bool graphicsTrace = false;\n    bool graphicsReference = false;")
    p=root/"src/renderer.cpp"
    shutil.copyfile(HERE/"trace.hpp",p.parent/"v49_trace.hpp")
    edit(p,'#include "v47_hot_uniform.hpp"','#include "v47_hot_uniform.hpp"\n#include "v49_trace.hpp"')
    edit(p,'''    std::unordered_map<std::uint32_t, std::uint32_t> diagnosticPrograms;''','''    std::unordered_map<std::uint32_t, std::uint32_t> diagnosticPrograms;
    work::GraphicsTrace graphicsTrace;''')
    edit(p,'''bool Renderer::beginFrame() {
    auto& vk = *impl_;''','''bool Renderer::beginFrame() {
    auto& vk = *impl_;
    if (vk.options.graphicsTrace)
        vk.graphicsTrace.begin(true,static_cast<unsigned long long>(vk.counters.frames+1));''')
    edit(p,'''void Renderer::finishFrame(bool readback) {
    auto& vk = *impl_;''','''void Renderer::finishFrame(bool readback) {
    auto& vk = *impl_;
    if (vk.graphicsTrace)
        vk.graphicsTrace.end(static_cast<unsigned long long>(vk.counters.frames+1));''')
    edit(p,'''void Renderer::beginPass(const Pass& pass) {
    auto& vk = *impl_;''','''void Renderer::beginPass(const Pass& pass) {
    auto& vk = *impl_;
    if (vk.graphicsTrace)
        vk.graphicsTrace.line("pass,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u",
            static_cast<unsigned long long>(vk.counters.frames+1),
            static_cast<unsigned long long>(pass.backbuffer?0:pass.outputs[0].target),
            static_cast<unsigned long long>(pass.depthTarget),unsigned(pass.outputCount),
            unsigned(pass.keepColor),unsigned(pass.keepDepth),unsigned(pass.readOnlyDepth),
            unsigned(pass.skipColorStoreMask),unsigned(pass.omittedColorMask));''')
    edit(p,'''void Renderer::draw(const Draw& info) {
    auto& vk = *impl_;''','''void Renderer::draw(const Draw& info) {
    auto& vk = *impl_;
    if (vk.graphicsTrace) {
        const auto frame=static_cast<unsigned long long>(vk.counters.frames+1);
        vk.graphicsTrace.line("draw,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu",
            frame,static_cast<unsigned long long>(info.program),unsigned(info.vertexCount),
            unsigned(info.indexCount),unsigned(info.firstIndex),unsigned(info.instanceCount),
            unsigned(info.state.depthTest),unsigned(info.state.depthWrite),
            unsigned(info.state.depthCompare),unsigned(info.state.stencilTest),
            unsigned(info.state.colorMask),unsigned(vk.queryActive),
            static_cast<unsigned long long>(info.vertexRegisters.revision),
            static_cast<unsigned long long>(info.pixelRegisters.revision));
        for(unsigned i=0;i<info.pixelTextures.size();++i)
            if(info.pixelTextures[i].image)
                vk.graphicsTrace.line("pixel_texture,%llu,%u,%llu,%llu,%u",frame,i,
                    static_cast<unsigned long long>(info.pixelTextures[i].image),
                    static_cast<unsigned long long>(info.pixelTextures[i].sampler),
                    unsigned(info.pixelTextures[i].srgb));
        for(unsigned i=0;i<info.vertexTextures.size();++i)
            if(info.vertexTextures[i].image)
                vk.graphicsTrace.line("vertex_texture,%llu,%u,%llu,%llu,%u",frame,i,
                    static_cast<unsigned long long>(info.vertexTextures[i].image),
                    static_cast<unsigned long long>(info.vertexTextures[i].sampler),
                    unsigned(info.vertexTextures[i].srgb));
    }''')
    edit(p,'''                              AttachmentBarriers* batch, bool discardContents) {
    const auto old = lastAccess(texture.layout);''','''                              AttachmentBarriers* batch, bool discardContents) {
    if (graphicsTrace)
        graphicsTrace.line("layout,%llu,%llu,%u,%u,%u",
            static_cast<unsigned long long>(counters.frames+1),
            static_cast<unsigned long long>(texture.id),unsigned(texture.layout),
            unsigned(layout),unsigned(discardContents));
    const auto old = lastAccess(texture.layout);''')
    edit(p,'''void Renderer::updateTexture(Texture id, Bytes pixels, const std::array<std::uint32_t, 6>& dirtyMips) {
    auto& vk = *impl_;''','''void Renderer::updateTexture(Texture id, Bytes pixels, const std::array<std::uint32_t, 6>& dirtyMips) {
    auto& vk = *impl_;
    if (vk.graphicsTrace)
        vk.graphicsTrace.line("texture_update,%llu,%llu,%llu,%016llx,%u,%u,%u,%u,%u,%u",
            static_cast<unsigned long long>(vk.counters.frames+1),static_cast<unsigned long long>(id),
            static_cast<unsigned long long>(pixels.size),
            static_cast<unsigned long long>(work::GraphicsTrace::sample(pixels.data,pixels.size)),
            dirtyMips[0],dirtyMips[1],dirtyMips[2],dirtyMips[3],dirtyMips[4],dirtyMips[5]);''')
    edit(p,'''void Renderer::releaseTexture(Texture id) {
    auto& vk = *impl_;''','''void Renderer::releaseTexture(Texture id) {
    auto& vk = *impl_;
    if (vk.graphicsTrace)
        vk.graphicsTrace.line("texture_release,%llu,%llu,%llu",
            static_cast<unsigned long long>(vk.counters.frames+1),
            static_cast<unsigned long long>(id),static_cast<unsigned long long>(vk.completed));''')
    edit(p,'''    frame.hotUniformSets.forgetPage(index);''','''    if (graphicsTrace)
        graphicsTrace.line("upload_page_release,%llu,%u,%llu",
            static_cast<unsigned long long>(counters.frames+1),index,
            static_cast<unsigned long long>(completed));
    frame.hotUniformSets.forgetPage(index);''')
    edit(p,'''    } else if (const auto hot = frame.hotUniformSets.find(key); hot) {''','''    } else if (const auto hot = options.graphicsReference ? VkDescriptorSet{} : frame.hotUniformSets.find(key); hot) {''')
    p=root/"bridge.cpp"
    edit(p,'''        o.validation = std::getenv("MAFIA2RE_VULKAN_VALIDATION") != nullptr;''','''        o.validation = std::getenv("MAFIA2RE_VULKAN_VALIDATION") != nullptr;
#if defined(__ANDROID__)
        if (o.androidWindow) {
            const bool sync=gameMarker("mafia2-gfx-sync.enable");
            const bool gpu=gameMarker("mafia2-gfx-gpuav.enable");
            o.validation = o.validation || sync || gpu || gameMarker("mafia2-gfx-validation.enable");
            if (sync) setenv("VK_LAYER_VALIDATE_SYNC","1",1);
            if (gpu) setenv("VK_LAYER_GPUAV_ENABLE","1",1);
            o.graphicsTrace = gameMarker("mafia2-gfx-trace.enable");
            o.graphicsReference = gameMarker("mafia2-gfx-reference.enable");
            if (o.graphicsReference) {
                o.strictEarlyReadDepth=false;
                o.exactRepeatedClears=false;
                o.maskedFragmentOmission=false;
                o.sparseInteriorGeometry=false;
                o.reuseUniformsAcrossFrames=false;
                o.dynamicRasterDepth=false;
                o.omitUnusedFragmentShaders=false;
                exactTileStores=false;
                useReadOnlyDepth=false;
                workReduction=false;
            }
            if (o.validation) logError("V49 validation", gpu ? "GPU-assisted requested" :
                sync ? "Synchronization requested" : "Core validation requested");
            if (o.graphicsTrace) logError("V49 trace","armed; create mafia2-gfx-capture.now during gameplay");
            if (o.graphicsReference) logError("V49 reference","conservative renderer options selected");
        }
#endif''')
    edit(p,"Mafia2 Vulkan V48 NativeWork","Mafia2 Vulkan V49 GraphicsDebug",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
