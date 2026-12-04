#include "quiet.hpp"
#include <cassert>
#include <cstdio>
int main(){
    using namespace m2v117;
    assert(diagnosticMarker("mafia2-vulkan-diagnostic-full.enable"));
    assert(diagnosticMarker("mafia2-vulkan-pass-profile.enable"));
    assert(diagnosticMarker("mafia2-vulkan-v111-uniform-path.enable"));
    assert(diagnosticMarker("mafia2-gfx-gpuav.enable"));
    assert(diagnosticMarker("mafia2-gfx-trace.enable"));
    assert(!diagnosticMarker("mafia2-gfx-sysmem-only.enable"));
    assert(!diagnosticMarker("mafia2-gfx-noubwc.enable"));
    assert(!diagnosticMarker("mafia2-gfx-reference.enable"));
    assert(!diagnosticMarker("mafia2-vulkan-diagnostic-reference.enable"));
    assert(!diagnosticMarker("mafia2-vulkan-v108-batch.enable"));
    assert(!diagnosticMarker("mafia2-vulkan-v94-demand-submit.enable"));
    unsigned calls=0;
    auto expensive=[&]{++calls;return true;};
    const bool active=!quiet && expensive();
    assert(active==!quiet && calls==unsigned(!quiet));
    std::printf("V117 %s: diagnostic gates and graphics policy separation passed\n",quiet?"production":"CI");
}
