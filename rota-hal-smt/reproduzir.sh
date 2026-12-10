#!/usr/bin/env bash
# Reproduz a rota HAL + SMT reaproveitando a imagem da Frente 1.
# O repositório é montado somente leitura (precisa de frente2/lockdown.hgl); a imagem da Frente 1 não é alterada.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
motor=${MOTOR_CONTAINER:-docker}
plataforma=${PLATAFORMA:-linux/amd64}
imagem=${IMAGEM:-lockdown-frente1:local}

if ! command -v "$motor" >/dev/null; then
    printf 'Motor de contêiner indisponível (%s).\n' "$motor" >&2
    exit 1
fi

if ! "$motor" image inspect "$imagem" >/dev/null 2>&1; then
    "$motor" build --platform "$plataforma" --build-arg "BUILD_JOBS=${BUILD_JOBS:-4}" \
        --tag "$imagem" ..
fi

"$motor" run --rm --platform "$plataforma" --network none --read-only \
    --tmpfs /tmp:rw,nosuid,nodev,mode=1777 -v "$PWD/..":/repo:ro -w /repo/rota-hal-smt \
    "$imagem" bash executar.sh
