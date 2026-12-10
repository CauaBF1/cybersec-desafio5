#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
motor=${MOTOR_CONTAINER:-docker}
imagem=lockdown-frente1:local

if ! command -v "$motor" >/dev/null; then
    printf 'Motor de contêiner indisponível (%s).\n' "$motor" >&2
    exit 1
fi

"$motor" build --platform linux/amd64 --build-arg "BUILD_JOBS=${BUILD_JOBS:-4}" \
    --tag "$imagem" .
"$motor" run --rm --platform linux/amd64 --network none --read-only \
    --tmpfs /tmp:rw,nosuid,nodev,mode=1777 "$imagem"
