#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export CS_UID=${CS_UID:-$(id -u)} CS_GID=${CS_GID:-$(id -g)}
compose=(docker compose --profile fastdl)
"${compose[@]}" config -q
./cs check
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile
root = Path("server/cstrike")
maps = list(root.glob("maps/*.bsp"))
sounds = list(root.glob("sound/AQS/*.wav"))
if not maps or not sounds:
    raise SystemExit("Trūksta žemėlapių arba AQS garsų")
print(f"FastDL: {len(maps)} BSP, {len(sounds)} AQS WAV")
if not Path("downloads/CS16-PBU.zip").exists():
    print("Svetainė be kliento")
    raise SystemExit(0)
with ZipFile("downloads/CS16-PBU.zip") as archive:
    if not any(Path(name).name.lower() == "hl.exe" for name in archive.namelist()):
        raise SystemExit("Kliento ZIP trūksta hl.exe")
    bad = archive.testzip()
    if bad:
        raise SystemExit(f"Sugadintas ZIP failas: {bad}")
print("Kliento ZIP patikrintas")
PY
if [[ ${1:-} == --check ]]; then exit 0; fi
docker info >/dev/null
mkdir -p .run backups public-state
"${compose[@]}" build panel public fastdl
"${compose[@]}" run --rm --no-deps panel ./cs check
# Compare every packaged file with the host without publishing any ports.
(
  sed 's|  |  cstrike/|' config/gg.sha256
  cd server
  sha256sum cstrike/maps/*.bsp cstrike/maps/fy_pool_day.res cstrike/sound/ambience/sprayer.wav cstrike/sound/AQS/*.wav
) | "${compose[@]}" run --rm -T --no-deps --entrypoint sh fastdl -c 'cd /usr/share/nginx/html && sha256sum -c -'
if [[ -f downloads/CS16-PBU.zip ]]; then
sha256sum downloads/CS16-PBU.zip | sed 's|downloads/|/srv/site/files/|' |
  "${compose[@]}" run --rm -T --no-deps --entrypoint sha256sum public -c -
else
  "${compose[@]}" run --rm -T --no-deps --entrypoint sh public -c 'test ! -e /srv/site/files/CS16-PBU.zip'
fi
echo 'Visi trys atvaizdai patikrinti. Paslaugos nepaleistos.'
