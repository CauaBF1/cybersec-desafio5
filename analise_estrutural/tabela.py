#!/usr/bin/env python3
"""Tabela por bit de saida: tamanho do cone, profundidade e entradas.

Serve de base para a comparacao manual x automatica: quanto maior o cone e
a profundidade, mais celulas a pessoa precisaria rastrear a mao.

Uso: python tabela.py ../synth.v [--csv tabela.csv] [--md tabela.md]
"""
import argparse
import re
import time

from estrutura import Netlist, por_barramento


def indice(s):
    m = re.search(r"\[(\d+)\]$", s)
    return int(m.group(1)) if m else -1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("netlist")
    ap.add_argument("--csv", default="tabela.csv")
    ap.add_argument("--md", default="tabela.md")
    a = ap.parse_args()

    n = Netlist.ler(a.netlist)
    prof = n.profundidades()
    linhas = []
    for s in sorted(n.saidas, key=indice):
        t0 = time.perf_counter()
        cs, es = n.cone(s)
        dt_ms = (time.perf_counter() - t0) * 1000
        d = prof.get(n.driver.get(n.resolver(s)), 0)
        b = por_barramento(es)
        linhas.append((s, len(cs), d, len(es), b.get("a", 0) + b.get("b", 0),
                       b.get("password", 0), dt_ms))

    cab = ["saida", "celulas_no_cone", "profundidade", "entradas",
           "entradas_a_b", "bits_senha", "tempo_auto_ms"]
    with open(a.csv, "w", encoding="utf-8") as f:
        f.write(",".join(cab) + "\n")
        for l in linhas:
            f.write(",".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in l) + "\n")

    with open(a.md, "w", encoding="utf-8") as f:
        f.write("| Saída | Células no cone | Profundidade | Entradas | a+b | Bits da senha | Tempo automático (ms) |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for l in linhas:
            f.write(f"| {l[0]} | {l[1]} | {l[2]} | {l[3]} | {l[4]} | {l[5]} | {l[6]:.2f} |\n")

    total = len(n.celulas)
    print(f"{len(linhas)} saidas, {total} celulas no total")
    for ref in (linhas[0], linhas[len(linhas) // 2], linhas[-1]):
        print(f"  {ref[0]:<8} {ref[1]:>4} celulas ({100 * ref[1] / total:.0f}% do circuito), "
              f"profundidade {ref[2]}, {ref[5]} bits de senha, {ref[6]:.2f} ms")
    print(f"Gravados: {a.csv}, {a.md}")


if __name__ == "__main__":
    main()
