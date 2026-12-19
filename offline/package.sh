#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
id=$(git rev-parse HEAD)
ref=refs/offline/$id
git rev-parse --verify "$ref" >/dev/null || { echo 'Paleisk ./offline/snapshot.sh'; exit 1; }
if [[ ${1:-} != --check ]]; then git merge-base --is-ancestor "$id" origin/main || { echo 'Pirmiausia git push origin main'; exit 1; } fi
if [[ ${1:-} != --check ]]; then ./offline/check-docker.sh; fi
mkdir -p dist
out=$PWD/dist
work=$(mktemp -d "$out/build.XXXXXX")
trap 'rm -rf "$work"' EXIT
name=CS16-Server-Offline
pkg="$work/$name"
mkdir "$pkg" "$work/src"
git archive "$ref" | tar -xf - -C "$work/src"
git rev-parse "$ref" > "$pkg/VERSION"
cd "$work/src"
tar -cf "$pkg/server.tar" server
cp AGENTS.md csadmin.py login.html index.html style.css ui.js admin.js live.html live.css live.js public.nginx compose.yaml offline/start.sh offline/README.md check-public.sh "$pkg/"
touch "$pkg/client.sha256"
if [[ -f downloads/CS16-PBU.zip ]]; then sha256sum downloads/CS16-PBU.zip > "$pkg/client.sha256"; fi
if [[ ${1:-} == --check ]]; then ./docker-build.sh --check; exit; fi
./docker-build.sh
docker image save -o "$pkg/images.tar" cs16-pbu-panel:local cs16-pbu-public:local cs16-pbu-fastdl:local
cd "$pkg"
sha256sum images.tar server.tar compose.yaml public.nginx client.sha256 AGENTS.md csadmin.py login.html index.html style.css ui.js admin.js live.html live.css live.js > SHA256SUMS
tar -C "$work" -czf "$work/package.tar.gz" "$name"
mv "$work/package.tar.gz" "$out/$name.tar.gz"
echo "$out/$name.tar.gz"
