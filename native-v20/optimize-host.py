from pathlib import Path
def edit(path, old, new):
    p=Path(path); s=p.read_text()
    if s.count(old)!=1: raise RuntimeError(f"Unexpected source: {path}: {old[:80]}")
    p.write_text(s.replace(old,new))
edit("src/native/main.cpp",'SettingInt("big_cores", 1)','SettingInt("big_cores", 0)')
edit("src/native/main.cpp",'setenv("DXVK_LOG_LEVEL", "info", 0);','setenv("DXVK_LOG_LEVEL", "none", 0);')
edit("src/native/main.cpp",'PerfHintStart(limit > 0 ? limit : 60);','PerfHintStart(limit > 0 ? limit : 120);')
edit("src/native/d3d9.cpp",'SettingInt("shader_prewarm", 6)','SettingInt("shader_prewarm", 1)')
edit("src/native/d3d9.cpp",'void PinToBigCores();  // main.cpp','void PinToBigCores();  // main.cpp\nnamespace native { extern std::atomic<int> g_fps_limit; }')
edit("src/native/d3d9.cpp",'static const int limit = SettingInt("fps_limit", 0);','static const int configured = SettingInt("fps_limit", 120); const int requested = g_fps_limit.load(std::memory_order_relaxed); const int limit = requested > 0 ? requested : configured;')
edit("src/native/d3d9.cpp",'Java_com_mafia2re_game_TouchControls_nativeSetFpsLimit(JNIEnv*, jclass, jint) {}','Java_com_mafia2re_game_TouchControls_nativeSetFpsLimit(JNIEnv*, jclass, jint fps) { if (fps >= 0 && fps <= 120) g_fps_limit.store(fps, std::memory_order_relaxed); }')
# Keep the existing driver environment, including UBWC; do not inject the old fallback.
edit("src/native/vulkan_driver.cpp",'        setenv("TU_DEBUG", "sysmem,noubwc", 0);','        // Preserve the base APK driver configuration; no forced sysmem/noubwc.')
# Native D3D9 bridge, not DXVK.
edit("src/native/Makefile",'-L$(DEPS)/lib -ldxvk_d3d9 -lSDL2','-L$(DEPS)/lib -lm2d3d9 -lSDL2')
# Preserve precise guest memory semantics and avoid fast-math.
edit("src/native/Makefile",'-std=c++17 -O2 -g -Wall','-std=c++17 -O2 -g0 -flto=thin -ffunction-sections -fdata-sections -Wall')

assert '\nnamespace native { extern std::atomic<int> g_fps_limit; }' in Path('src/native/d3d9.cpp').read_text()
