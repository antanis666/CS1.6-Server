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
  if [[ -f "$game/pbu_small.txt" ]]; then extra+=("$game/pbu_small.txt"); fi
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
  for list in "$game/mapcycle.txt" "$game/addons/amxmodx/configs/maps.ini"; do
    awk '{sub(/\r$/,"")} /^;/ {print;next} NF && !seen[$1]++' config/rotation.txt "$list" > "$list.new"
    mv "$list.new" "$list"
  done;;
fastdl)
  mkdir -p fastdl/cstrike/{maps,sound/ambience}
  cp "$game"/maps/{*.bsp,fy_pool_day.res} fastdl/cstrike/maps/
  cp "$game/sound/ambience/sprayer.wav" fastdl/cstrike/sound/ambience/
  cp -r "$game/sound/AQS" fastdl/cstrike/sound/;;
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
web) exec python3 panel.py;;
start|stop|cmd) exec python3 panel.py "$@";;
*) echo './cs web | start [map] | stop | cmd "status" | check | backup | maps | fastdl'; exit 2;;
esac
