#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
game=server/cstrike
case ${1:-web} in
backup)
  umask 077
  mkdir -p backups
  file=$(mktemp backups/config-$(date +%Y%m%d-%H%M%S)-XXXXXX.tar.gz)
  trap 'rm -f "$file"' ERR
  extra=()
  for f in "$game"/pbu_*.txt; do [[ ! -f "$f" ]] || extra+=("$f"); done
  tar czf "$file" "${extra[@]}" "$game"/*.cfg "$game/mapcycle.txt" "$game/addons/amxmodx/configs" "$game/addons/metamod/plugins.ini" "$game/addons/reunion/reunion.cfg" "$game/addons/yapb/conf"
  tar tzf "$file" >/dev/null
  echo "$file";;
maps)
  sha256sum --check config/maps.sha256
  ./cs backup
  while read -r hash path; do
    [[ "$path" != *.bsp ]] || install -m644 "$path" "$game/maps/"
  done < config/maps.sha256
  install -Dm644 downloads/maps/sprayer.wav "$game/sound/ambience/sprayer.wav"
  install -m644 downloads/maps/fy_pool_day.res "$game/maps/"
  for list in "$game/mapcycle.txt"; do
    awk '{sub(/\r$/,"")} /^;/ {print;next} NF && !seen[$1]++' config/rotation.txt "$list" > "$list.new"
    mv "$list.new" "$list"
  done;;
fastdl)
  mkdir -p fastdl/cstrike/{maps,sound/ambience}
  cp "$game"/maps/{*.bsp,fy_pool_day.res} fastdl/cstrike/maps/
  cp "$game/sound/ambience/sprayer.wav" fastdl/cstrike/sound/ambience/
  cp -r "$game/sound/AQS" fastdl/cstrike/sound/
  while read -r hash path; do
    install -Dm644 "$game/$path" "fastdl/cstrike/$path"
  done < config/gg.sha256;;
check)
  bash -n install.sh
  bash -n install-aqs.sh
  sha256sum --check config/maps.sha256
  for f in downloads/maps/*; do
    dest="$game/maps/${f##*/}"
    [[ $f != *.wav ]] || dest="$game/sound/ambience/${f##*/}"
    cmp "$f" "$dest"
  done
  test -x server/hlds_linux
  cd "$game"
  while read -r m rest; do [[ -z "$m" || "$m" == //* ]] || test -s "maps/${m%$'\r'}.bsp" || { echo "Missing map $m"; exit 1; }; done < mapcycle.txt
  while read -r p; do test -s "$p" || { echo "Missing $p"; exit 1; }; done < <(awk '/^linux /{print $2}' addons/metamod/plugins.ini; awk '/^[a-zA-Z0-9_]+\.amxx/{print "addons/amxmodx/plugins/"$1}' addons/amxmodx/configs/plugins.ini; grep -oE 'AQS/[a-zA-Z0-9_./-]+\.wav' addons/amxmodx/configs/AQS.ini|sed 's|^|sound/|')
  echo 'Files OK';;
update-modes)
  amx="$game/addons/amxmodx"
  if [[ -f "$amx/data/pbu_status.txt" ]] && (( $(date +%s) - $(stat -c %Y "$amx/data/pbu_status.txt") < 15 )); then
    echo "Veikia žaidimas. Įskiepį atnaujink per pertrauką." >&2
    exit 1
  fi
  ./cs backup
  (cd "seed/$game" && sha256sum --quiet -c ../../../config/gg.sha256)
  for plugin in pbu_modes pbu_rtv; do
    cmp "plugins/$plugin.sma" "seed/$amx/scripting/$plugin.sma"
    test -s "seed/$amx/plugins/$plugin.amxx"
  done
  while read -r hash path; do
    if [[ -e "$game/$path" ]] && ! cmp -s "seed/$game/$path" "$game/$path"; then
      echo "Skiriasi $game/$path. Esamas failas nepakeistas." >&2
      exit 1
    fi
  done < config/gg.sha256
  while read -r hash path; do
    [[ -e "$game/$path" ]] || install -Dm644 "seed/$game/$path" "$game/$path"
  done < config/gg.sha256
  for f in config/pbu_*.txt; do
    [[ -e "$game/${f##*/}" ]] || install -m644 "$f" "$game/"
  done
  [[ -e "$amx/configs/pbu_gg.ini" ]] || install -m644 "seed/$amx/configs/pbu_gg.ini" "$amx/configs/pbu_gg.ini"
  [[ -e "$amx/configs/pbu_dm.ini" ]] || install -m644 "seed/$amx/configs/pbu_dm.ini" "$amx/configs/pbu_dm.ini"
  mkdir -p backups
  for f in "seed/$amx"/configs/dm_spawns/*.ini; do
    dest="$amx/configs/dm_spawns/${f##*/}"
    [[ -e "$dest" ]] || install -Dm644 "$f" "$dest"
  done
  saved=$(mktemp -d backups/modes-XXXXXXXX)
  cp -p "$amx"/plugins/pbu_{modes,rtv}.amxx "$amx"/scripting/pbu_{modes,rtv}.sma "$saved/"
  for f in scripting/pbu_{modes,rtv}.sma plugins/pbu_{modes,rtv}.amxx; do
    tmp=$(mktemp "$amx/$f.XXXXXXXX")
    install -m644 "seed/$amx/$f" "$tmp"
    mv -f "$tmp" "$amx/$f"
  done
  python3 -c 'import panel; panel.sync_maps()'
  echo "PBU Modes 1.7 + RTV 1.1 · kopija $saved";;
admin) shift; exec python3 csadmin.py "$@";;
web) exec python3 panel.py;;
start|stop|cmd|sv_lan) exec python3 panel.py "$@";;
*) echo './cs web | start [map] | stop | cmd "status" | check | backup | maps | fastdl | update-modes | admin setup | admin serve'; exit 2;;
esac
