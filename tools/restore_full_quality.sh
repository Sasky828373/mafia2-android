#!/usr/bin/env bash
# Restore full graphics without touching saves or game assets.
set -euo pipefail
adb get-state >/dev/null
adb shell sh -s <<'SH'
set -eu
p=com.mafia2re.game
d=/sdcard/Android/data/$p/files
cd "$d"
am force-stop "$p"
test -f mafia2re.ini || { echo "mafia2re.ini missing"; exit 1; }
backup="mafia2re.ini.before-full-quality.$(date +%Y%m%d-%H%M%S)"
test ! -e "$backup"
cp mafia2re.ini "$backup"
# The parser is case-insensitive, and the last assignment wins.
# Remove old overrides for these keys, keeping every unrelated setting.
tmp=mafia2re.ini.full-quality.tmp
test ! -e "$tmp"
awk '{
  line=$0
  sub(/^[[:space:]]*/, "", line)
  if (tolower(line) ~ /^(game_detail|game_ao|game_shadows|game_geometry|texture_skip_mips|cloth_iterations|shadow_render|v25_env_faces_per_frame|v25_debug_skip_depth_ps|cpu_profile)[[:space:]]*=/) next
  print
}' mafia2re.ini > "$tmp"
cat >> "$tmp" <<'INI'

# Restored full graphics
game_detail=2
game_ao=1
game_shadows=2
game_geometry=2
texture_skip_mips=0
cloth_iterations=0
shadow_render=1
v25_env_faces_per_frame=6
v25_debug_skip_depth_ps=0
cpu_profile=0
INI
mv "$tmp" mafia2re.ini
# Retain the proven sysmem-only driver mode, without forcing noubwc.
rm -f mafia2-gfx-noubwc.enable mafia2-gfx-sysmem.enable
touch mafia2-gfx-sysmem-only.enable
echo "Full graphics restored. Original INI: $d/$backup"
echo "Restart the game. Existing optional diagnostic/AB markers are otherwise unchanged."
SH
