#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -e server || -L server || -e downloads/maps || -L downloads/maps ]]; then
  echo 'Jau yra server/ arba downloads/maps/. Naudok naują projekto kopiją.' >&2
  exit 1
fi
temp=$(mktemp -d .setup.XXXXXX)
trap 'rm -rf "$temp"' EXIT
cp -a seed/server "$temp/"
game="$temp/server/cstrike"
mkdir -p "$game"/{logs,addons/amxmodx/logs,addons/yapb/data/{logs,pwf,train,graph}}
salt=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
sed -i "s/OFFLINE_SALT/$salt/" "$game/addons/reunion/reunion.cfg"
mkdir -p downloads backups public-state .run
cp -a seed/downloads/maps downloads/
mv -T "$temp/server" server
./cs check
