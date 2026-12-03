#!/usr/bin/env bash
# Install only the pinned SDK component if its actual files are not usable.
set -euo pipefail
: "${ANDROID_HOME:?ANDROID_HOME must be set}"
sdkmanager="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
case "$1" in
  ndk)
    package="ndk;28.2.13676358"
    dir="$ANDROID_HOME/ndk/28.2.13676358"
    revision="28.2.13676358"
    ;;
  build-tools)
    package="build-tools;35.0.0"
    dir="$ANDROID_HOME/build-tools/35.0.0"
    revision="35.0.0"
    ;;
  *) exit 2;;
esac
valid() {
  [[ -f "$dir/source.properties" ]] &&
  grep -Eq "^Pkg[.]Revision[[:space:]]*=[[:space:]]*${revision//./[.]}[[:space:]]*$" "$dir/source.properties" || return 1
  if [[ "$1" == ndk ]]; then
    local bin="$dir/toolchains/llvm/prebuilt/linux-x86_64/bin"
    [[ -x "$bin/aarch64-linux-android26-clang" && -x "$bin/llvm-nm" ]] &&
      "$bin/aarch64-linux-android26-clang" --version >/dev/null
  else
    [[ -x "$dir/apksigner" && -x "$dir/zipalign" ]]
  fi
}
for attempt in 1 2 3 4; do
  if valid "$1"; then
    echo "$package verified"
    exit 0
  fi
  # Only remove the exact unusable pinned installation, not other SDKs.
  if [[ -d "$dir" ]]; then rm -rf -- "$dir"; fi
  echo "Installing $package (attempt $attempt/4)"
  if "$sdkmanager" "$package" && valid "$1"; then
    echo "$package verified"
    exit 0
  fi
  if [[ "$attempt" != 4 ]]; then sleep "$((attempt * 10))"; fi
done
echo "::error::Failed to install a usable $package after four attempts"
exit 1
