#!/usr/bin/env bash
set -euo pipefail
P=com.mafia2re.game
D=/sdcard/Android/data/$P/files
mode="${1:-}"
case "$mode" in
  normal|reference|sync|gpuav|validation|noubwc|sysmem)
    adb shell am force-stop "$P"
    adb shell "rm -f '$D'/mafia2-gfx-*.enable '$D'/mafia2-gfx-capture.now"
    adb shell touch "$D/mafia2-gfx-trace.enable" "$D/mafia2-vulkan-diagnostic-full.enable"
    if [[ "$mode" != normal ]]; then adb shell touch "$D/mafia2-gfx-$mode.enable"; fi
    adb logcat -c
    echo "Modus: $mode. Spiel manuell starten, bis zur Fehlerstelle gehen; dann capture ausführen."
    ;;
  capture)
    adb shell touch "$D/mafia2-gfx-capture.now"
    echo "Trace angefordert: maximal 30 Bilder/100000 Zeilen, einmal pro Spielstart. Bildschirmvideo zusätzlich aufnehmen."
    ;;
  collect)
    dest="$HOME/Mafia2-GraphicsDebug-$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$dest"
    adb logcat -d -v threadtime > "$dest/logcat.txt"
    adb shell am force-stop "$P"
    # Collect actual filenames, including timestamped startup/native logs.
    # Restrict to diagnostic files; do not copy game assets or saves.
    adb shell "for f in '$D'/mafia2-graphics-trace*.csv '$D'/mafia2-native*.log '$D'/mafia2-vulkan-startup*.log '$D'/mafia2-vulkan-profil*.csv '$D'/mafia2-vulkan-ubwc*.log; do [ ! -f \"\$f\" ] || printf '%s\\n' \"\$f\"; done; true" |
      tr -d '\r' | while IFS= read -r f; do
        [[ -n "$f" ]] && adb pull "$f" "$dest/" || true
      done
    adb shell "ls -l '$D'" > "$dest/files.txt"
    echo "Diagnose: $dest"
    ;;
  off)
    adb shell am force-stop "$P"
    adb shell "rm -f '$D'/mafia2-gfx-*.enable '$D'/mafia2-gfx-capture.now '$D'/mafia2-vulkan-diagnostic-full.enable"
    ;;
  *) echo "Usage: bash GraphicsDebug.sh normal|reference|sync|gpuav|validation|noubwc|sysmem|capture|collect|off"; exit 2;;
esac
