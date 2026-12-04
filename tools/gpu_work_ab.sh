#!/usr/bin/env bash
# V109+ independent GPU A/B runs; preserve known-good sysmem and all INI data.
set -euo pipefail
test "$#" = 1 || { echo "Usage: bash gpu_work_ab.sh MODE"; exit 2; }
mode=$1
case "$mode" in
baseline|batch|overwrite|depth-vertex|depth-readonly|early-read|early-write|submit512|submit1024|demand-submit|shader|restore) ;;
*) echo "Modes: baseline batch overwrite depth-vertex depth-readonly early-read early-write submit512 submit1024 demand-submit shader restore"; exit 2;;
esac
adb get-state >/dev/null
adb shell "sh -s '$mode'" <<'SH'
set -eu
mode=$1
p=com.mafia2re.game
d=/sdcard/Android/data/$p/files
cd "$d"
test ! -d .audit-marker-backup || { echo "Restore audit_device.sh's backup first"; exit 1; }
backup=.gpu-work-ab-backup
managed="mafia2-gfx-noubwc.enable mafia2-gfx-sysmem.enable mafia2-gfx-sysmem-only.enable mafia2-gfx-allow-gmem.enable mafia2-gfx-reference.enable mafia2-vulkan-v24-fast.enable mafia2-vulkan-v108-batch.enable mafia2-vulkan-v108-overwrite.enable mafia2-vulkan-v89-depth-vertex.enable mafia2-vulkan-v89-readonly-depth.enable mafia2-vulkan-writable-depth.enable mafia2-vulkan-v39-early-read-depth.enable mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v58-experimental-blend.enable mafia2-vulkan-v59-experimental-write-depth.enable mafia2-vulkan-v59-reference-write-depth.enable mafia2-vulkan-single-submit.enable mafia2-vulkan-v94-demand-submit.enable mafia2-vulkan-v94-batch512.enable mafia2-vulkan-v94-batch1024.enable mafia2-vulkan-v84-performance-shaders.enable mafia2-vulkan-v93-performance-passes.enable mafia2-vulkan-diagnostics.enable mafia2-vulkan-pass-profile.enable mafia2-vulkan-profile.enable mafia2-vulkan-diagnostic-full.enable mafia2-gfx-sync.enable mafia2-gfx-validation.enable mafia2-gfx-gpuav.enable mafia2-gfx-trace.enable"
if [ "$mode" = restore ] && [ ! -d "$backup" ]; then echo "No backup"; exit 0; fi
if [ "$mode" != restore ] && [ -f ab_off ]; then
    echo "ab_off exists: remove that experiment yourself before comparing full graphics."
    exit 1
fi
am force-stop "$p"
if [ "$mode" = restore ]; then
    for m in $managed; do
        if [ -f "$backup/$m" ]; then cp "$backup/$m" "$m"; else rm -f "$m"; fi
    done
    retired="$backup.restored"
    test ! -e "$retired"
    mv "$backup" "$retired"
    for m in $managed; do rm -f "$retired/$m"; done
    rmdir "$retired"
    echo "Original managed markers restored. Restart the game."
    exit 0
fi
if [ ! -d "$backup" ]; then
    pending="$backup.pending"
    test ! -e "$pending" || { echo "Incomplete marker backup; inspect $pending"; exit 1; }
    mkdir "$pending"
    for m in $managed; do
        if [ -f "$m" ]; then cp "$m" "$pending/$m"; fi
    done
    mv "$pending" "$backup"
fi
for m in $managed; do rm -f "$m"; done
touch mafia2-gfx-sysmem-only.enable mafia2-vulkan-diagnostics.enable
case "$mode" in
baseline) touch mafia2-vulkan-v48-reference-depth.enable;;
batch) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v108-batch.enable;;
overwrite) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v108-overwrite.enable;;
depth-vertex) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v89-depth-vertex.enable;;
depth-readonly) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v89-readonly-depth.enable;;
early-read) ;;
early-write) touch mafia2-vulkan-v59-experimental-write-depth.enable;;
submit512) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v94-batch512.enable;;
submit1024) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v94-batch1024.enable;;
demand-submit) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v94-demand-submit.enable;;
shader) touch mafia2-vulkan-v48-reference-depth.enable mafia2-vulkan-v93-performance-passes.enable;;
esac
echo "Mode: $mode (explicit sysmem only; UBWC not forcibly disabled)"
echo "INI unchanged; verify full graphics, cpu_profile=0 and same FPS limit before comparing."
echo "Active markers:"
for f in *.enable; do [ ! -f "$f" ] || printf '%s\n' "$f"; done
echo "Restart, use identical save/route and warm-up. Check graphics and startup log. If artifacts return, restore or baseline immediately."
SH
