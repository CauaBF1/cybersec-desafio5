#!/usr/bin/env bash
# Rota SMT via Yosys: acha a senha por cobertura e prova que ela soma para todo (a, b).
# Usa yosys-smtbmc com Z3 (o ambiente não tem sby nem yices).
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
YOSYS=${YOSYS:-yosys}
SMTBMC=${SMTBMC:-yosys-smtbmc}
SYNTH=../desafio/synth.v
temporario=$(mktemp -d)
trap 'rm -rf -- "$temporario"' EXIT

para_smt2() { # $1 = topo, $2 = saída; demais = arquivos Verilog
    local topo=$1 saida=$2
    shift 2
    "$YOSYS" -Q -q -p "
        read_verilog -formal -I . $*;
        prep -top $topo -flatten;
        async2sync;
        write_smt2 -wires $saida
    "
}

printf '\n== 1. Cobertura: senha livre, 16 amostras de (a, b) ==\n'
python3 gerar_testbench.py cobertura > "$temporario/top.v"
para_smt2 top "$temporario/top.smt2" "$SYNTH" "$temporario/top.v"
"$SMTBMC" -s z3 -c -t 1 --noprogress --dump-vcd "$temporario/cobertura.vcd" "$temporario/top.smt2"
senha=$(python3 ler_senha_vcd.py "$temporario/cobertura.vcd")
texto=$(python3 -c "print(bytes.fromhex('$senha').decode('ascii', 'replace'))")
printf 'senha encontrada: 0x%s (%s)\n' "$senha" "$texto"

printf '\n== 2. Prova: com essa senha, c == a + b para TODO (a, b) ==\n'
python3 gerar_testbench.py prova "$senha" > "$temporario/prova.v"
para_smt2 prova "$temporario/prova.smt2" "$SYNTH" "$temporario/prova.v"
"$SMTBMC" -s z3 -t 1 --noprogress "$temporario/prova.smt2"

printf '\n== 3. Controle: bit 0 da senha invertido deve FALHAR ==\n'
errada=$(printf '%012x' $(( 0x$senha ^ 1 )))
python3 gerar_testbench.py prova "$errada" > "$temporario/errada.v"
para_smt2 prova "$temporario/errada.smt2" "$SYNTH" "$temporario/errada.v"
if "$SMTBMC" -s z3 -t 1 --noprogress "$temporario/errada.smt2"; then
    echo "Controle falhou: senha errada foi aceita" >&2
    exit 1
fi
printf 'flag: wctf{%s}\n' "$texto"
