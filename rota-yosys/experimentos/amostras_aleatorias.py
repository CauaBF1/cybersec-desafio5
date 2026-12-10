"""Quantos pares (a, b) aleatórios bastam para a síntese acertar a senha de primeira?

O write-up do CloudLabs usa 16 pares aleatórios e conta que a primeira tentativa,
com um par só, deu uma senha errada. Este experimento mede isso: para cada
quantidade N de pares e várias sementes, faz uma única síntese (cover) com N pares
aleatórios, sem restrição de ASCII, e depois prova a senha encontrada com (a, b)
livres. Conta quantas vezes a senha da síntese já era válida.

Uso: python3 amostras_aleatorias.py --synth synth.v --hgl lockdown.hgl --csv saida.csv
"""
import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "solver"))

import celulas_da_hgl  # noqa: E402
from yosys_smt import Ambiente  # noqa: E402

UNLOCK = 0x756E4C30634B
OUTRA = 0x756F4CB0634B


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synth", required=True)
    ap.add_argument("--hgl", required=True)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--sementes", type=int, default=20)
    ap.add_argument("--ns", default="1,2,3,4,6,8,12,16")
    ap.add_argument("--ascii", action="store_true",
                    help="exige os 6 bytes entre 0x20 e 0x7e, como a rota de apoio da frente 4")
    args = ap.parse_args()

    amb = Ambiente(args.synth, celulas_da_hgl.verilog(args.hgl))
    extras = [f"(password[{8*k+7}:{8*k}] >= 8'h20 && password[{8*k+7}:{8*k}] <= 8'h7e)"
              for k in range(6)] if args.ascii else []
    linhas = []
    for n in map(int, args.ns.split(",")):
        acertos = 0
        for semente in range(args.sementes):
            rng = random.Random(semente)
            amostras = [(rng.getrandbits(32), rng.getrandbits(32)) for _ in range(n)]
            senha = amb.sintese(amostras, extras=extras)
            valida = amb.prova(senha) is None
            acertos += valida
            qual = "unL0cK" if senha == UNLOCK else "uoL\\xb0cK" if senha == OUTRA else "inválida"
            linhas.append({"ascii": int(args.ascii), "n": n, "semente": semente, "senha": f"{senha:012x}",
                           "valida": int(valida), "qual": qual})
        print(f"{'ASCII ' if args.ascii else ''}N = {n:>2}: {acertos}/{args.sementes} sínteses já deram senha válida")

    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main()
