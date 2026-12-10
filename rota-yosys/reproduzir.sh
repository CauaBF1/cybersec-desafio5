#!/usr/bin/env bash
# Reproduz a rota Yosys da frente 5 na imagem da frente 1, sem rede.
# O repositório entra somente leitura; só rota-yosys/resultados é gravável.
#   ./reproduzir.sh               rota CEGIS
#   ./reproduzir.sh experimentos  rota CEGIS + experimento + medição de tempos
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

mkdir -p resultados
"$motor" run --rm --platform "$plataforma" --network none --read-only \
    --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,nosuid,nodev,mode=1777 \
    -v "$PWD/..":/repo:ro -v "$PWD/resultados":/repo/rota-yosys/resultados:rw \
    -e EXECUCOES="${EXECUCOES:-10}" -w /repo/rota-yosys \
    "$imagem" bash executar.sh "$@"
