#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=${1:-http://127.0.0.1:8085}
base=${base%/}
get() { curl -fsS --connect-timeout 5 "$base/$1"; }
get live >/dev/null
get status | python3 -c 'import json,sys; d=json.load(sys.stdin); assert isinstance(d["online"],bool) and "playerlist" in d and "lines" not in d'
for path in api ui.js .run/key server.cfg files/CS16-PBU.zip files/CS16-PBU.zip.sha256; do
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$base/$path")" = 404
done
