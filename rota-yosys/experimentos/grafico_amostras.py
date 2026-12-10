"""Gráfico do experimento de pares aleatórios, para o slide (fundo escuro do deck).

Uso: python3 grafico_amostras.py ../resultados ../texto/figuras/amostras.png
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FUNDO, TEXTO, SECUNDARIO, GRADE = "#1c2a35", "#eef2f4", "#9fb0bb", "#33434f"
SERIES = [("amostras_aleatorias.csv", "sem restrição", "#2fb3a6", "o"),
          ("amostras_aleatorias_ascii.csv", "com restrição de ASCII", "#d28e05", "s")]


def taxa(caminho):
    total, validas = defaultdict(int), defaultdict(int)
    for linha in csv.DictReader(open(caminho)):
        n = int(linha["n"])
        total[n] += 1
        validas[n] += int(linha["valida"])
    ns = sorted(total)
    return ns, [100 * validas[n] / total[n] for n in ns]


def main():
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    fig.patch.set_facecolor(FUNDO)
    ax.set_facecolor(FUNDO)
    for arquivo, nome, cor, marcador in SERIES:
        ns, ys = taxa(pasta / arquivo)
        ax.plot(ns, ys, color=cor, lw=2, marker=marcador, ms=7,
                markeredgecolor=FUNDO, markeredgewidth=2)
        ax.annotate(f"{nome}: {ys[-1]:.0f}%", (ns[-1], ys[-1]), xytext=(-6, 14 if "ASCII" in nome else -20),
                    textcoords="offset points", ha="right", color=TEXTO, fontsize=10)
    ax.axvline(16, color=SECUNDARIO, lw=1, ls=":")
    ax.text(15.8, 4, "16 pares\n(write-up)", color=SECUNDARIO, fontsize=9, ha="right")
    ax.set_xticks([1, 2, 3, 4, 6, 8, 12, 16])
    ax.set_ylim(0, 105)
    ax.set_yticks(range(0, 101, 25))
    ax.set_yticklabels([f"{v}%" for v in range(0, 101, 25)])
    ax.set_xlabel("pares (a, b) aleatórios na síntese", color=SECUNDARIO)
    ax.set_ylabel("sínteses com senha válida", color=SECUNDARIO)
    ax.set_title("Senha certa na primeira síntese, por número de pares (20 sementes)",
                 color=TEXTO, fontsize=12, loc="left")
    ax.tick_params(colors=SECUNDARIO)
    ax.grid(axis="y", color=GRADE, lw=0.8)
    for lado in ax.spines.values():
        lado.set_visible(False)
    fig.tight_layout()
    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(saida, facecolor=FUNDO)


if __name__ == "__main__":
    main()
