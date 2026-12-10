#!/usr/bin/env bash
# Roda as duas rotas dentro do ambiente da Frente 1 (HAL, Yosys 0.23, Z3 4.8.12).
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

printf '\n===== Rota HAL + Z3 (ForAll) =====\n'
python3 rota_hal.py

printf '\n===== Rota Yosys / yosys-smtbmc / Z3 =====\n'
bash yosys/executar.sh
