#!/usr/bin/env bash
# Rota Yosys / yosys-smtbmc / Z3 da frente 5, dentro do ambiente da frente 1.
#   ./executar.sh              rota CEGIS (senha, prova, ASCII e controles de ordem dos bits)
#   ./executar.sh experimentos  também roda o experimento de amostras e a medição de tempos
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
REPO=$(cd .. && pwd)
SYNTH=$REPO/rota-hal-smt/desafio/synth.v
HGL=$REPO/frente2/lockdown.hgl
RES=${RESULTADOS:-resultados}

printf '\n== Versões ==\n'
printf 'Arquitetura %s\n' "$(uname -m)"
yosys -V
z3 --version
dpkg-query -W -f='${Package} ${Version}\n' yosys z3 python3-z3
python3 --version
sha256sum "$SYNTH" "$HGL"

printf '\n== Células geradas a partir de %s ==\n' "${HGL#"$REPO"/}"
python3 solver/celulas_da_hgl.py "$HGL" --tabela

printf '\n== CEGIS com yosys-smtbmc ==\n'
python3 solver/cegis.py --synth "$SYNTH" --hgl "$HGL" --json "$RES/cegis.json"

if [ "${1:-}" = experimentos ]; then
    printf '\n== Experimento: pares aleatórios por síntese ==\n'
    python3 experimentos/amostras_aleatorias.py --synth "$SYNTH" --hgl "$HGL" \
        --csv "$RES/amostras_aleatorias.csv"
    python3 experimentos/amostras_aleatorias.py --synth "$SYNTH" --hgl "$HGL" \
        --ascii --csv "$RES/amostras_aleatorias_ascii.csv"

    printf '\n== Medição de tempo das rotas (%s execuções) ==\n' "${EXECUCOES:-10}"
    python3 experimentos/medir_tempos.py --repo "$REPO" --n "${EXECUCOES:-10}" \
        --json "$RES/tempos.json"
fi
