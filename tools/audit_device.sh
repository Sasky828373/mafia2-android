#!/usr/bin/env bash
# Copilot audit F1/F2/F3/F11: repeatable, reversible on-device comparisons.
set -euo pipefail
P=com.mafia2re.game
D=/sdcard/Android/data/$P/files
usage() { echo "Usage: bash audit_device.sh prepare MODE | collect [DIR] | restore"; echo "MODE: normal noubwc sysmem-only sysmem reference stores textures uniforms geometry fragment depth"; }
if [ "$#" -lt 1 ]; then usage; exit 2; fi
action=$1
case "$action" in
prepare|restore)
    mode=normal
    if [ "$action" = prepare ]; then
        if [ "$#" -ne 2 ]; then usage; exit 2; fi
        mode=$2
        case "$mode" in normal|noubwc|sysmem-only|sysmem|reference|stores|textures|uniforms|geometry|fragment|depth) ;; *) usage; exit 2;; esac
    fi
    adb get-state >/dev/null
    adb shell "sh -s '$action' '$mode' '$P' '$D'" <<'SH'
set -eu
action=$1; mode=$2; p=$3; d=$4
backup="$d/.audit-marker-backup"
managed="mafia2-gfx-noubwc.enable mafia2-gfx-sysmem-only.enable mafia2-gfx-sysmem.enable mafia2-gfx-reference.enable mafia2-gfx-sync.enable mafia2-gfx-gpuav.enable mafia2-gfx-validation.enable mafia2-gfx-trace.enable mafia2-gfx-capture.now mafia2-vulkan-diagnostic-full.enable mafia2-vulkan-v33-reference-stores.enable mafia2-vulkan-v53-reference-textures.enable mafia2-vulkan-reference-uniforms.enable mafia2-vulkan-v38-reference-geometry.enable mafia2-vulkan-v38-reference-fragment.enable mafia2-vulkan-v48-reference-depth.enable"
test -d "$d" || { echo "App data directory missing"; exit 1; }
if [ "$action" = restore ] && [ ! -d "$backup" ]; then
    echo "No active audit marker backup"; exit 0
fi
am force-stop "$p"
if [ "$action" = restore ]; then
    # Keep the backup intact until every marker has been restored.
    for m in $managed; do
        if [ -f "$backup/$m" ]; then cp "$backup/$m" "$d/$m"; else rm -f "$d/$m"; fi
    done
    retired="$backup.restored"
    test ! -e "$retired" || { echo "Previous backup cleanup needs inspection: $retired"; exit 1; }
    mv "$backup" "$retired"
    for m in $managed; do rm -f "$retired/$m"; done
    rmdir "$retired"
    echo "Original managed markers restored. Restart the game."
    exit 0
fi
if [ ! -d "$backup" ]; then
    pending="$backup.pending"
    test ! -e "$pending" || { echo "Incomplete previous backup: $pending (original markers untouched)"; exit 1; }
    mkdir "$pending"
    for m in $managed; do
        if [ -f "$d/$m" ]; then cp "$d/$m" "$pending/$m"; fi
    done
    mv "$pending" "$backup"
fi
for m in $managed; do rm -f "$d/$m"; done
case "$mode" in
normal) ;;
noubwc|sysmem-only|sysmem|reference) touch "$d/mafia2-gfx-$mode.enable";;
stores) touch "$d/mafia2-vulkan-v33-reference-stores.enable";;
textures) touch "$d/mafia2-vulkan-v53-reference-textures.enable";;
uniforms) touch "$d/mafia2-vulkan-reference-uniforms.enable";;
geometry) touch "$d/mafia2-vulkan-v38-reference-geometry.enable";;
fragment) touch "$d/mafia2-vulkan-v38-reference-fragment.enable";;
depth) touch "$d/mafia2-vulkan-v48-reference-depth.enable";;
esac
echo "Mode: $mode. Active marker files (other markers may confound comparisons):"
for f in "$d"/*.enable; do [ ! -f "$f" ] || basename "$f"; done
echo "Settings (not modified):"
if [ -f "$d/mafia2re.ini" ]; then
    grep -E '^[[:space:]]*(fps_limit|perf_stats|cpu_profile|io_stats|shadow_render|shader_prewarm|big_cores|event_apc_wait)[[:space:]]*=' "$d/mafia2re.ini" || true
fi
echo "Start manually; use identical save, route, settings and driver. Collect while the game is foregrounded."
SH
    ;;
collect)
    adb get-state >/dev/null
    out="$HOME/Mafia2-Audit-$(date +%Y%m%d-%H%M%S)"
    if [ "$#" -ge 2 ]; then out=$2; fi
    mkdir -p "$out"
    adb shell pidof "$P" > "$out/pid.txt" || true
    if ! grep -q '[0-9]' "$out/pid.txt"; then echo "Warning: game process not running"; fi
    adb shell dumpsys display > "$out/display.txt"
    adb shell dumpsys SurfaceFlinger > "$out/surfaceflinger.txt"
    adb shell dumpsys SurfaceFlinger --list > "$out/layers.txt"
    adb shell dumpsys thermalservice > "$out/thermal.txt" || true
    adb shell "for f in '$D'/*.enable; do [ ! -f \"\$f\" ] || basename \"\$f\"; done; true" > "$out/markers.txt"
    adb shell "for f in '$D'/mafia2-vulkan-startup*.log '$D'/mafia2-native*.log '$D'/mafia2-vulkan-ubwc*.log '$D'/mafia2-vulkan-profil*.csv '$D'/mafia2-vulkan-surface.log '$D'/mafia2-vulkan-uniform-path.log; do [ ! -f \"\$f\" ] || printf '%s\n' \"\$f\"; done; true" |
        tr -d '\r' | while IFS= read -r f; do [ -z "$f" ] || adb pull "$f" "$out/" || true; done
    echo "Saved $out. Compare timestamps and actual TU_DEBUG in startup logs; requested flags alone are not proof. Display dumps can contain other app/layer names; review before sharing."
    ;;
*) usage; exit 2;;
esac
