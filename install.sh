#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SERVER_DIR="$ROOT/server"
DL_DIR="$ROOT/downloads"
TMP_DIR="$(mktemp -d)"
cleanup() {
  local status=$?
  rm -rf "$TMP_DIR"
  exit "$status"
}
trap cleanup EXIT

REHLDS_VERSION=3.15.0.896
REGAMEDLL_VERSION=5.30.0.814
METAMOD_R_VERSION=1.3.0.149
AMXX_BUILD=5491
REUNION_VERSION=0.2.0.25
YAPB_VERSION=4.4.957

command -v curl >/dev/null || { echo 'Missing curl' >&2; exit 1; }
command -v unzip >/dev/null || { echo 'Missing unzip' >&2; exit 1; }
command -v tar >/dev/null || { echo 'Missing tar' >&2; exit 1; }
command -v python3 >/dev/null || { echo 'Missing python3' >&2; exit 1; }
command -v file >/dev/null || { echo 'Missing file utility' >&2; exit 1; }

if [[ -L "$SERVER_DIR" ]] || { [[ -e "$SERVER_DIR" ]] && ! rmdir -- "$SERVER_DIR" 2>/dev/null; }; then
  echo 'Existing server protected. Use an empty directory for a fresh installation.' >&2
  exit 1
fi
mkdir -p "$SERVER_DIR" "$DL_DIR" "$TMP_DIR/steamcmd"

fetch() {
  local url="$1" out="$2"
  if [[ -s "$out" ]]; then
    echo "Using cached $(basename "$out")"
    return
  fi
  echo "Downloading ${url##*/}"
  curl --fail --location --retry 3 --retry-all-errors --connect-timeout 15 "$url" -o "$out.part"
  [[ -s "$out.part" ]] || { echo "Empty download: $url" >&2; exit 1; }
  mv "$out.part" "$out"
}

fetch https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz "$TMP_DIR/steamcmd.tar.gz"
tar -xzf "$TMP_DIR/steamcmd.tar.gz" -C "$TMP_DIR/steamcmd"
"$TMP_DIR/steamcmd/steamcmd.sh" +force_install_dir "$SERVER_DIR" +login anonymous +app_set_config 90 mod cstrike +app_update 90 -beta steam_legacy validate +quit
[[ -x "$SERVER_DIR/hlds_run" ]] || { echo 'SteamCMD did not install the Linux HLDS server' >&2; exit 1; }
touch "$SERVER_DIR/.steam-legacy-installed"

download_github_asset() {
  local repo="$1" tag="$2" asset_regex="$3" dest="$4"
  local api_name="${repo//\//_}-${tag}"
  local api="$TMP_DIR/${api_name}.json" url
  fetch "https://api.github.com/repos/${repo}/releases/tags/${tag}" "$api"
  url="$(python3 - "$api" "$asset_regex" <<'PY'
import json, re, sys
with open(sys.argv[1], encoding='utf-8') as f:
    release = json.load(f)
matches = [a['browser_download_url'] for a in release.get('assets', [])
           if re.search(sys.argv[2], a.get('name', ''), re.I)]
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one asset matching {sys.argv[2]!r}; found {matches}")
print(matches[0])
PY
  )"
  fetch "$url" "$dest"
}

download_github_asset rehlds/ReHLDS "$REHLDS_VERSION" '^rehlds-bin-.*\.zip$' "$DL_DIR/rehlds.zip"
download_github_asset rehlds/ReGameDLL_CS "$REGAMEDLL_VERSION" '^regamedll-bin-.*\.zip$' "$DL_DIR/regamedll.zip"
download_github_asset rehlds/Metamod-R "$METAMOD_R_VERSION" '^metamod-bin-.*\.zip$' "$DL_DIR/metamod-r.zip"
download_github_asset rehlds/ReUnion "$REUNION_VERSION" '^reunion-.*\.zip$' "$DL_DIR/reunion.zip"
fetch "https://www.amxmodx.org/amxxdrop/1.10/amxmodx-1.10.0-git${AMXX_BUILD}-base-linux.tar.gz" "$DL_DIR/amxx-base.tar.gz"
fetch "https://www.amxmodx.org/amxxdrop/1.10/amxmodx-1.10.0-git${AMXX_BUILD}-cstrike-linux.tar.gz" "$DL_DIR/amxx-cstrike.tar.gz"
fetch "https://github.com/yapb/yapb/releases/download/${YAPB_VERSION}/yapb-${YAPB_VERSION}-linux.tar.xz" "$DL_DIR/yapb-linux.tar.xz"

for archive in "$DL_DIR"/*.zip; do
  unzip -q "$archive" -d "$TMP_DIR/$(basename "$archive" .zip)"
done
mkdir -p "$TMP_DIR/yapb"
tar -xJf "$DL_DIR/yapb-linux.tar.xz" -C "$TMP_DIR/yapb"

find_one() {
  local dir="$1" pattern="$2" result
  result="$(find "$dir" -type f -name "$pattern" -print -quit)"
  [[ -n "$result" ]] || { echo "Could not locate $pattern in $dir" >&2; exit 1; }
  printf '%s' "$result"
}

# Linux i386 only: do not copy any Windows/macOS artifacts from upstream archives.
ENGINE="$(find_one "$TMP_DIR/rehlds" engine_i486.so)"
GAMEDLL="$(find_one "$TMP_DIR/regamedll" cs.so)"
METAMOD="$(find_one "$TMP_DIR/metamod-r" metamod_i386.so)"
REUNION="$(find_one "$TMP_DIR/reunion" reunion_mm_i386.so)"
REUNION_CFG="$(find_one "$TMP_DIR/reunion" reunion.cfg)"
YAPB="$(find_one "$TMP_DIR/yapb" yapb.so)"
file "$ENGINE" "$GAMEDLL" "$METAMOD" "$REUNION" "$YAPB"
install -m 0755 "$ENGINE" "$SERVER_DIR/engine_i486.so"
install -D -m 0755 "$GAMEDLL" "$SERVER_DIR/cstrike/dlls/cs.so"
install -D -m 0755 "$METAMOD" "$SERVER_DIR/cstrike/addons/metamod/dlls/metamod_i386.so"
install -D -m 0755 "$REUNION" "$SERVER_DIR/cstrike/addons/reunion/reunion_mm_i386.so"
REUNION_CFG_DEST="$SERVER_DIR/cstrike/addons/reunion/reunion.cfg"
if [[ ! -s "$REUNION_CFG_DEST" ]]; then
  install -D -m 0644 "$REUNION_CFG" "$REUNION_CFG_DEST"
fi
python3 - "$REUNION_CFG_DEST" <<'PY'
import pathlib, re, secrets, sys
p = pathlib.Path(sys.argv[1])
text = p.read_text()
settings = {
    # Assign emulator / legacy clients server-generated IDs, not claimed Steam IDs.
    "cid_NoSteam47": "3",
    "cid_NoSteam48": "3",
    "cid_RevEmu": "3",
    "cid_RevEmu2013": "3",
    "cid_SC2009": "3",
    "cid_OldRevEmu": "3",
    "cid_SteamEmu": "3",
    "cid_AVSMP": "3",
}
for key, value in settings.items():
    text, count = re.subn(rf"(?m)^(\s*{key}\s*=\s*).*$", rf"\g<1>{value}", text, count=1)
    if count != 1:
        raise SystemExit(f"Missing {key} in ReUnion config")
text, count = re.subn(r"(?m)^(\s*AuthVersion\s*=\s*)\d+\s*$", r"\g<1>3", text, count=1)
if count != 1:
    raise SystemExit("Missing AuthVersion in ReUnion config")
match = re.search(r"(?m)^\s*SteamIdHashSalt\s*=\s*(.*?)\s*$", text)
if not match:
    raise SystemExit("Missing SteamIdHashSalt in ReUnion config")
if not match.group(1):
    salt = secrets.token_hex(32)
    text, count = re.subn(r"(?m)^(\s*SteamIdHashSalt\s*=\s*).*$", rf"\g<1>{salt}", text, count=1)
else:
    count = 1
if count != 1:
    raise SystemExit("Missing SteamIdHashSalt in ReUnion config")
p.write_text(text)
PY
install -D -m 0755 "$YAPB" "$SERVER_DIR/cstrike/addons/yapb/bin/yapb.so"
cp -a "$TMP_DIR/yapb"/* "$SERVER_DIR/cstrike/"
chmod u+x "$SERVER_DIR/cstrike/addons/yapb/data"/{logs,pwf,train}
sed -i 's/^yb_show_latency .*/yb_show_latency "1"/' "$SERVER_DIR/cstrike/addons/yapb/conf/yapb.cfg"

tar -xzf "$DL_DIR/amxx-base.tar.gz" -C "$SERVER_DIR/cstrike"
tar -xzf "$DL_DIR/amxx-cstrike.tar.gz" -C "$SERVER_DIR/cstrike"
install -D -m 0644 "$ROOT/server.cfg" "$SERVER_DIR/cstrike/server.cfg"

AMXX="$SERVER_DIR/cstrike/addons/amxmodx"
install -Dm644 "$ROOT/config/lt_names.cfg" "$SERVER_DIR/cstrike/addons/yapb/conf/lang/lt_names.cfg"
install -m644 "$ROOT/config/lt_chat.cfg" "$SERVER_DIR/cstrike/addons/yapb/conf/lang/en_chat.cfg"
install -m644 "$ROOT/config"/pbu_*.txt "$SERVER_DIR/cstrike/"
while read -r hash path; do
  install -Dm644 "$ROOT/seed/server/cstrike/$path" "$SERVER_DIR/cstrike/$path"
done < "$ROOT/config/gg.sha256"
sed -i -e 's/^yb_quota_mode .*/yb_quota_mode "fill"/' -e 's/^yb_quota .*/yb_quota "10"/' -e 's/^yb_difficulty_auto .*/yb_difficulty_auto "1"/' "$SERVER_DIR/cstrike/addons/yapb/conf/yapb.cfg"
mkdir -p "$AMXX/configs/dm_spawns"
install -m644 "$ROOT/seed/server/cstrike/addons/amxmodx/configs/dm_spawns/"*.ini "$AMXX/configs/dm_spawns/"
install -m644 "$ROOT/seed/server/cstrike/addons/amxmodx/configs/pbu_gg.ini" "$AMXX/configs/pbu_gg.ini"
install -m644 "$ROOT/seed/server/cstrike/addons/amxmodx/configs/pbu_dm.ini" "$AMXX/configs/pbu_dm.ini"
for plugin in pbu_names pbu_modes pbu_admin pbu_rtv pbu_status pbu_perf; do
  install -m644 "$ROOT/plugins/$plugin.sma" "$AMXX/scripting/"
  (
    cd "$AMXX/scripting"
    ./amxxpc "$plugin.sma" "-o../plugins/$plugin.amxx"
  )
done
printf 'en\n' > "$AMXX/configs/pbu_names.ini"
sed -i '1i pbu_admin.amxx\npbu_modes.amxx' "$AMXX/configs/plugins.ini"
printf '\npbu_names.amxx\npbu_rtv.amxx\npbu_status.amxx\npbu_perf.amxx\n' >> "$AMXX/configs/plugins.ini"

cat > "$SERVER_DIR/cstrike/addons/metamod/plugins.ini" <<'EOF'
linux addons/reunion/reunion_mm_i386.so
linux addons/amxmodx/dlls/amxmodx_mm_i386.so
linux addons/yapb/bin/yapb.so
EOF

python3 - "$SERVER_DIR/cstrike/liblist.gam" <<'PY'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
text = p.read_text(errors='replace')
text, count = re.subn(r'(?m)^\s*gamedll_linux\s+"[^"]*"',
                      'gamedll_linux "addons/metamod/dlls/metamod_i386.so"', text, count=1)
if count != 1:
    raise SystemExit('Could not update gamedll_linux in liblist.gam')
p.write_text(text)
PY

cat > "$SERVER_DIR/INSTALL-VERSIONS.txt" <<EOF
ReHLDS $REHLDS_VERSION
ReGameDLL_CS $REGAMEDLL_VERSION
Metamod-R $METAMOD_R_VERSION
AMX Mod X 1.10 build $AMXX_BUILD (base + Counter-Strike addon)
ReUnion $REUNION_VERSION (Steam + legacy auth compatibility module)
YaPB $YAPB_VERSION (Linux i386)
Installed from a clean SteamCMD app 90 steam_legacy download on $(date -u +%F).
EOF

echo 'Fresh server files installed in:' "$SERVER_DIR"
echo 'Review ReUnion configuration and set server passwords before exposing the server.'
echo 'Launch manually with: cd server && ./hlds_run -game cstrike -console -port 27015 +maxplayers 16 +map de_dust2'
