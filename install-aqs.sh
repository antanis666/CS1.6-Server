#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="$ROOT/server/cstrike"
AMXX_DIR="$GAME_DIR/addons/amxmodx"
SCRIPTS_DIR="$AMXX_DIR/scripting"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for tool in curl unzip; do
  command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done
[[ -x "$SCRIPTS_DIR/amxxpc" ]] || {
  echo 'AMX Mod X compiler not found. Run install.sh first.' >&2
  exit 1
}
[[ -f "$AMXX_DIR/configs/plugins.ini" ]] || {
  echo 'AMX Mod X plugins.ini not found. Run install.sh first.' >&2
  exit 1
}

"$ROOT/cs" backup
ARCHIVE="$TMP_DIR/aqs.zip"
curl --fail --location --retry 3 --connect-timeout 15 \
  'https://github.com/ClaudiuHKS/AdvancedQuakeSounds/archive/refs/heads/master.zip' \
  -o "$ARCHIVE"
unzip -q "$ARCHIVE" -d "$TMP_DIR"
SOURCE_DIR="$TMP_DIR/AdvancedQuakeSounds-master"
[[ -s "$SOURCE_DIR/AQS.sma" && -s "$SOURCE_DIR/AQS.ini" && -d "$SOURCE_DIR/sound/AQS" ]] || {
  echo 'Downloaded AdvancedQuakeSounds archive is missing expected files.' >&2
  exit 1
}

install -m 0644 "$SOURCE_DIR/AQS.sma" "$SCRIPTS_DIR/AQS.sma"
(
  cd "$SCRIPTS_DIR"
  ./amxxpc AQS.sma -o"$AMXX_DIR/plugins/AQS.amxx"
)

[[ -f "$AMXX_DIR/configs/AQS.ini" ]] || install -m 0644 "$SOURCE_DIR/AQS.ini" "$AMXX_DIR/configs/AQS.ini"
# Keep this lightweight: no SQL storage is needed for sound preferences here.
sed -E -i 's/^SQL ON\/ OFF[[:space:]]*=.*/SQL ON\/ OFF =           0/' "$AMXX_DIR/configs/AQS.ini"
mkdir -p "$GAME_DIR/sound/AQS"
cp -a "$SOURCE_DIR/sound/AQS/." "$GAME_DIR/sound/AQS/"

PLUGIN_LIST="$AMXX_DIR/configs/plugins.ini"
TMP_PLUGIN_LIST="$TMP_DIR/plugins.ini"
awk '$0 !~ /^[[:space:]]*(AQS|quake_sounds)\.amxx([[:space:];]|$)/' "$PLUGIN_LIST" > "$TMP_PLUGIN_LIST"
install -m 0644 "$TMP_PLUGIN_LIST" "$PLUGIN_LIST"
printf '\n; Advanced Quake Sounds\nAQS.amxx\n' >> "$PLUGIN_LIST"


echo 'Advanced Quake Sounds installed. FastDL must serve the cstrike/sound/AQS/ files.'
echo 'Change map or restart the server to load it.'
