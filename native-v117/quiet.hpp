#pragma once
#include <cstring>
namespace m2v117 {
#if defined(__ANDROID__) || defined(M2V117_TEST_QUIET)
inline constexpr bool quiet=true;
#else
inline constexpr bool quiet=false;
#endif
// Only observational markers. Keep sysmem/GMEM, graphics reference,
// shader modes, cache, resolution, quality and submission markers intact.
inline bool diagnosticMarker(const char* name){
    constexpr const char* names[]={
        "mafia2-vulkan-diagnostic-full.enable",
        "mafia2-vulkan-diagnostics.enable",
        "mafia2-vulkan-profile.enable",
        "mafia2-vulkan-pass-profile.enable",
        "mafia2-vulkan-v111-uniform-path.enable",
        "mafia2-vulkan-ubwc.enable",
        "mafia2-gfx-sync.enable",
        "mafia2-gfx-gpuav.enable",
        "mafia2-gfx-validation.enable",
        "mafia2-gfx-trace.enable",
        "mafia2-gfx-capture.now"
    };
    for(const auto* n:names)if(std::strcmp(n,name)==0)return true;
    return false;
}
}
