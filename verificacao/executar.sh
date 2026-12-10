#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
temporario=$(mktemp -d)
trap 'rm -rf -- "$temporario"' EXIT

printf '\n== Versões ==\n'
printf 'HAL (revisão) '
cat /usr/local/share/lockdown-frente1/hal-revision
hal --version
yosys -V
z3 --version
dpkg-query -W -f='${Package} ${Version}\n' yosys libz3-dev python3-z3 z3
printf 'yosys-smtbmc fornecido por '
dpkg-query -S "$(command -v yosys-smtbmc)"

printf '\n== HAL ==\n'
python3 verificar_hal.py

printf '\n== Yosys / yosys-smtbmc / Z3 ==\n'
yosys -Q -q -p "
    read_verilog -formal circuito.v celula.v propriedade.sv;
    prep -top propriedade -flatten;
    select -assert-count 1 t:\$assert;
    write_smt2 -wires $temporario/circuito.smt2
"
yosys-smtbmc -s z3 -t 1 "$temporario/circuito.smt2"
