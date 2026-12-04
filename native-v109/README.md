# V109 NativeRetirement

The baseline D3D9 host checked g_graves.empty() outside g_mutex while other game threads could append to the vector. The frame counter was likewise shared without atomic synchronization. V109 uses an atomic pending flag and frame counter and retains the original mutex, three-frame grace period, RefCount, ForgetResource, Forget and Release ordering. With chronological insertion under the same mutex and a captured current frame, only the ready prefix needs processing; unready entries are no longer copied over themselves. Full reset still drains every entry. This addresses a data race and some CPU work when retiring buffers, not measured frame or GPU load.

V105–V108 remain cumulative, including full graphics defaults and device-confirmed sysmem on Adreno840v2. Existing INI overrides still win. The independent experimental GPU modes remain off by default to avoid reintroducing flicker. No new GPU work elimination is claimed for V109 itself.

100000 chronological/wraparound test cases are included in x86-64 and ARM64 CI. The actual build and device validation are pending at commit time.

Build requested: cumulative V105–V109 integration, native regression tests and signed Android ARM64 APK.
