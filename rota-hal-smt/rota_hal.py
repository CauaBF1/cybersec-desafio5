"""Rota HAL + Z3 do LockDown.

1. Importa desafio/synth.v no HAL com a gate library da Frente 2 (frente2/lockdown.hgl;
   a example_library.hgl não define NAND, então a importação automática falha).
2. Análise estrutural: o que cada bit de `password` alimenta.
3. Extrai do HAL a lista de portas e entrega ao núcleo SMT (netlist_z3.py), que
   resolve com z3.ForAll(a, b): c == a + b.

Uso (dentro do ambiente da Frente 1):  python3 rota_hal.py
"""

import re
import sys
from collections import Counter
from pathlib import Path

import hal_py

import netlist_z3

AQUI = Path(__file__).resolve().parent
NETLIST = AQUI / "desafio" / "synth.v"
BIBLIOTECA = AQUI.parent / "frente2" / "lockdown.hgl"


def nome_do_sinal(rede):
    """O HAL escreve a[12] como a(12); o núcleo SMT usa a notação do Verilog."""
    return re.sub(r"\((\d+)\)", r"[\1]", rede.name)


def importar():
    hal_py.plugin_manager.load_all_plugins()
    netlist = hal_py.NetlistFactory.load_netlist(NETLIST, BIBLIOTECA)
    if netlist is None:
        raise SystemExit("HAL não conseguiu importar synth.v com frente2/lockdown.hgl")
    return netlist


def portas_do_hal(netlist):
    """Converte as portas do HAL para o formato (tipo, nome, {pino: sinal})."""
    portas = []
    for gate in netlist.get_gates():
        tipo = gate.type.name
        if tipo not in netlist_z3.FUNCOES:  # ignora VCC/GND, se existirem
            continue
        pinos = {}
        for pino in gate.type.input_pins:
            pinos[pino.name] = nome_do_sinal(gate.get_fan_in_net(pino))
        for pino in gate.type.output_pins:
            pinos[pino.name] = nome_do_sinal(gate.get_fan_out_net(pino))
        portas.append((tipo, gate.name, pinos))
    return portas


def analise_estrutural(netlist):
    """Tipo de porta que cada bit da senha alimenta, e o que vem depois."""
    por_tipo = Counter()
    for rede in netlist.get_nets():
        m = re.fullmatch(r"password\[(\d+)\]|password\((\d+)\)", rede.name)
        if not m:
            continue
        destinos = [e.gate for e in rede.destinations]
        por_tipo.update(g.type.name for g in destinos)
        assert len(destinos) == 1, f"{rede.name} alimenta {len(destinos)} portas"
    return por_tipo


def main():
    try:
        netlist = importar()
        portas = portas_do_hal(netlist)
        contagem = Counter(t for t, _, _ in portas)
        print(f"HAL importou {len(portas)} portas: {dict(sorted(contagem.items()))}")
        print("portas que recebem cada bit da senha:", dict(analise_estrutural(netlist)))
        del netlist
    finally:
        # O HAL 4.4.1 precisa descarregar os plugins antes de o Python encerrar.
        hal_py.plugin_manager.unload_all_plugins()

    netlist_z3.relatorio(netlist_z3.resolver(portas))


if __name__ == "__main__":
    sys.exit(main())
