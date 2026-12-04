#!/usr/bin/env bash
# Quiet A/B on V144; no INI, GPU driver, game saves or diagnostic changes.
set -euo pipefail
mode=${1:-}
case "$mode" in baseline|high|no-shader|no-depth|no-batch|no-submit|no-early-blend|no-read-depth|no-reject|opaque-depth|no-identity|colorless|restore) ;; *) echo "Usage: $0 baseline|high|no-shader|no-depth|no-batch|no-submit|no-early-blend|no-read-depth|no-reject|opaque-depth|no-identity|colorless|restore"; exit 2;; esac
adb get-state >/dev/null
adb shell "sh -s '$mode'" <<'SH'
set -eu
mode=$1
p=com.mafia2re.game
cd /sdcard/Android/data/$p/files
backup=.v144-profile-backup
markers="mafia2-v144-baseline.enable mafia2-v144-no-shader.enable mafia2-v144-no-depth-vertex.enable mafia2-v144-no-batch.enable mafia2-v144-no-submit.enable mafia2-v146-no-early-blend.enable mafia2-v147-no-read-depth.enable mafia2-v148-no-early-reject.enable mafia2-v148-opaque-early-depth.enable mafia2-v149-no-identity.enable mafia2-v149-colorless.enable"
am force-stop "$p"
if [ "$mode" = restore ]; then
    [ -d "$backup" ] || { echo "No backup"; exit 0; }
    for f in $markers; do
        if [ -f "$backup/$f" ]; then cp "$backup/$f" "$f"; else rm -f "$f"; fi
    done
    for f in $markers; do rm -f "$backup/$f"; done
    rmdir "$backup"
    echo "V144 markers restored"
    exit 0
fi
# Do not silently override existing experimental/reference/driver choices.
for f in mafia2-gfx-reference.enable mafia2-vulkan-v24-fast.enable mafia2-vulkan-v108-overwrite.enable mafia2-vulkan-v108-batch.enable mafia2-vulkan-v89-depth-vertex.enable mafia2-vulkan-v94-batch512.enable mafia2-vulkan-v94-batch1024.enable mafia2-vulkan-v94-demand-submit.enable mafia2-vulkan-single-submit.enable mafia2-vulkan-v84-performance-shaders.enable mafia2-vulkan-v93-performance-passes.enable; do
    if [ -f "$f" ]; then echo "Existing override: $f (remove manually before controlled A/B)"; exit 1; fi
done
if [ ! -d "$backup" ]; then
    test ! -e "$backup.pending"
    mkdir "$backup.pending"
    for f in $markers; do if [ -f "$f" ]; then cp "$f" "$backup.pending/$f"; fi; done
    mv "$backup.pending" "$backup"
fi
for f in $markers; do rm -f "$f"; done
case "$mode" in
baseline) touch mafia2-v144-baseline.enable;;
no-shader) touch mafia2-v144-no-shader.enable;;
no-depth) touch mafia2-v144-no-depth-vertex.enable;;
no-batch) touch mafia2-v144-no-batch.enable;;
no-submit) touch mafia2-v144-no-submit.enable;;
no-early-blend) touch mafia2-v146-no-early-blend.enable;;
no-read-depth) touch mafia2-v147-no-read-depth.enable;;
no-reject) touch mafia2-v148-no-early-reject.enable;;
opaque-depth) touch mafia2-v148-opaque-early-depth.enable;;
no-identity) touch mafia2-v149-no-identity.enable;;
colorless) touch mafia2-v149-colorless.enable;;
esac
echo "V144 mode: $mode. Restart game, same save/route, graphics and 120 FPS. No diagnostic markers created."
SH
