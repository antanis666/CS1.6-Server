#!/usr/bin/env bash
set -euo pipefail
docker info >/dev/null
for image in nginx:alpine debian:bookworm-slim; do
  if docker image inspect "$image" >/dev/null 2>&1; then continue; fi
  if ! docker pull "$image"; then
    echo "Nepavyko gauti $image. Kompiuterio DNS patikra:" >&2
    for host in registry-1.docker.io auth.docker.io deb.debian.org; do
      if getent ahosts "$host" >/dev/null; then
        echo "$host OK"
      else
        echo "$host DNS klaida"
      fi
    done
    exit 1
  fi
done
