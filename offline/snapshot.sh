#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git diff --quiet HEAD -- || { echo 'Pirmiausia įrašyk kodo pakeitimus į Git.'; exit 1; }
./docker-build.sh --check
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive HEAD | tar -xf - -C "$work"
files=(server downloads/maps)
if [[ -f downloads/CS16-PBU.zip ]]; then files+=(downloads/CS16-PBU.zip); fi
tar --exclude=logs --exclude=cl_dlls --exclude=steamapps --exclude='*.ztmp' --exclude='*.log' \
    --exclude='*.dem' --exclude='*.dmp' --exclude='csstats.dat' --exclude='pbu_*.txt.tmp' \
    --exclude='*/data/pbu_*' --exclude='pbu_bans.ini' --exclude=banned.cfg --exclude=listip.cfg \
    --exclude=users.ini --exclude=sql.cfg -cf - "${files[@]}" |
    tar -xf - -C "$work"
export GIT_DIR="$(git rev-parse --absolute-git-dir)" GIT_WORK_TREE="$work" GIT_INDEX_FILE="$work/.snapshot-index"
cd "$work"
game=server/cstrike
sed -i -E 's/^[[:space:]]*(sv_password|rcon_password|sv_downloadurl)[[:space:]].*/\1 ""/I; s/^sv_lan .*/sv_lan 1/' "$game/server.cfg"
sed -i -E 's/^[[:space:]]*SteamIdHashSalt[[:space:]]*=.*/SteamIdHashSalt = OFFLINE_SALT/' "$game/addons/reunion/reunion.cfg"
grep -q '^SteamIdHashSalt = OFFLINE_SALT' "$game/addons/reunion/reunion.cfg"
touch "$game/addons/amxmodx/configs/users.ini"
./cs check
git read-tree HEAD
git add -f -- "${files[@]}"
tree=$(git write-tree)
ref=refs/offline/$(git rev-parse HEAD)
old=$(git rev-parse --verify -q "$ref" || true)
parents=(-p HEAD)
if [[ -n $old ]]; then parents+=(-p "$old"); fi
id=$(git -c user.name=antanis666 -c user.email=antanis666@users.noreply.github.com commit-tree "$tree" "${parents[@]}" -m 'Vietinė CS 1.6 kopija su žaidimo failais')
git update-ref "$ref" "$id" "$old"
echo "$ref -> $id"
