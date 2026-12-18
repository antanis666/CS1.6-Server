#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=${1:-http://127.0.0.1:8085}
base=${base%/}
get() { curl -fsS --connect-timeout 5 "$base/$1"; }
get live >/dev/null
get status | python3 -c 'import json,sys; d=json.load(sys.stdin); assert isinstance(d["online"],bool) and "playerlist" in d and "lines" not in d'
for path in api ui.js .run/key server.cfg; do
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$base/$path")" = 404
done
zip=files/CS16-PBU.zip
if [[ ! -s client.sha256 && ! -f downloads/CS16-PBU.zip ]]; then
  get '' | grep -q '<section id="download" hidden>'
  for path in "$zip" "$zip.sha256"; do
    test "$(curl -sS -o /dev/null -w '%{http_code}' "$base/$path")" = 404
  done
  echo 'Svetainė veikia be kliento.'
  exit 0
fi
get '' | grep -q '<section id="download">'
if [[ -s client.sha256 ]]; then hash=$(cut -d" " -f1 client.sha256); else hash=$(sha256sum downloads/CS16-PBU.zip | cut -d" " -f1); fi
test "$(get "$zip.sha256" | cut -d' ' -f1)" = "$hash"
test "$(get "$zip" | sha256sum | cut -d' ' -f1)" = "$hash"
echo 'Viešas puslapis, būsena ir ZIP patikrinti.'
