#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export CS_UID=$(id -u) CS_GID=$(id -g)
export FASTDL_PORT=${FASTDL_PORT:-18080}
dc=(docker compose --profile fastdl)
sha256sum -c SHA256SUMS
docker load -i images.tar
mkdir -p backups .run public-state
chmod 755 public-state
if [[ ! -e server ]]; then
  temp=$(mktemp -d .seed.XXXXXX)
  trap 'rm -rf "$temp"' EXIT
  tar -xf server.tar -C "$temp"
  game="$temp/server/cstrike"
  mkdir -p "$game"/{logs,addons/amxmodx/logs,addons/yapb/data/{logs,pwf,train,graph}}
  salt=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
  sed -i "s/OFFLINE_SALT/$salt/" "$game/addons/reunion/reunion.cfg"
  mv -T "$temp/server" server
fi
"${dc[@]}" up -d --no-build --pull never --wait --wait-timeout 100
if [[ ${1:-} != --no-game ]]; then
  "${dc[@]}" exec -T panel ./cs start
fi
printf 'Valdymas: http://127.0.0.1:8765/#%s\n' "$(cat .run/key)"
echo 'Svetainė: http://127.0.0.1:8085/'
