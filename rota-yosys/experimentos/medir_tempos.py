"""Compara tempo e tamanho do código das rotas, todas na mesma máquina e na mesma imagem.

Rotas medidas (cada execução é um processo novo, de ponta a ponta):
  hal_z3        : rota-hal-smt/rota_hal.py           (frente 4: HAL + Z3 ForAll)
  yosys_amostra : rota-hal-smt/yosys/executar.sh     (rota Yosys de apoio, 16 pares aleatórios)
  yosys_cegis   : rota-yosys/solver/cegis.py         (frente 5: Yosys + CEGIS)

Também roda fases_hal.py para separar importação e resolução na rota HAL.

Uso (no ambiente da frente 1): python3 medir_tempos.py --repo /repo --n 10 --json saida.json
"""
import argparse
import json
import platform
import statistics
import subprocess
import time
from pathlib import Path


def rotas(repo):
    r = Path(repo)
    return {
        "hal_z3": (["python3", "rota_hal.py"], r / "rota-hal-smt"),
        "yosys_amostra": (["bash", "yosys/executar.sh"], r / "rota-hal-smt"),
        "yosys_cegis": (["python3", "cegis.py", "--synth", str(r / "rota-hal-smt/desafio/synth.v"),
                         "--hgl", str(r / "frente2/lockdown.hgl")], r / "rota-yosys/solver"),
    }


# Arquivos que cada rota precisou escrever para modelar o problema.
CODIGO = {
    "hal_z3": ["rota-hal-smt/rota_hal.py", "rota-hal-smt/netlist_z3.py"],
    "yosys_amostra": ["rota-hal-smt/yosys/executar.sh", "rota-hal-smt/yosys/gerar_testbench.py",
                      "rota-hal-smt/yosys/ler_senha_vcd.py", "rota-hal-smt/yosys/structs.sv"],
    "yosys_cegis": ["rota-yosys/solver/cegis.py", "rota-yosys/solver/yosys_smt.py",
                    "rota-yosys/solver/celulas_da_hgl.py", "rota-yosys/solver/conversao.py"],
}


def linhas_de_codigo(caminho):
    """Linhas não vazias que não são só comentário nem docstring."""
    n, em_doc = 0, False
    for linha in Path(caminho).read_text().splitlines():
        s = linha.strip()
        if s.startswith('"""'):
            if not (len(s) > 3 and s.endswith('"""')):
                em_doc = not em_doc
            continue
        if em_doc or not s or s.startswith(("#", "//")):
            continue
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--json", required=True)
    args = ap.parse_args()

    resultado = {"maquina": platform.machine(), "n": args.n, "rotas": {}, "fases_hal": []}
    for nome, (cmd, cwd) in rotas(args.repo).items():
        tempos = []
        for i in range(args.n):
            t0 = time.perf_counter()
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            tempos.append(time.perf_counter() - t0)
            if r.returncode != 0 or "wctf{unL0cK}" not in r.stdout:
                raise SystemExit(f"{nome} falhou na execução {i}:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        loc = {f: linhas_de_codigo(Path(args.repo) / f) for f in CODIGO[nome]}
        resultado["rotas"][nome] = {
            "tempos_s": tempos, "mediana_s": statistics.median(tempos),
            "min_s": min(tempos), "max_s": max(tempos),
            "linhas_de_codigo": loc, "linhas_total": sum(loc.values()),
        }
        print(f"{nome:<14} mediana {statistics.median(tempos):6.2f} s "
              f"(min {min(tempos):.2f}, max {max(tempos):.2f}), {sum(loc.values())} linhas")

    fases = Path(__file__).resolve().parent / "fases_hal.py"
    for _ in range(args.n):
        r = subprocess.run(["python3", str(fases), str(Path(args.repo) / "rota-hal-smt")],
                           capture_output=True, text=True)
        resultado["fases_hal"].append(json.loads(r.stdout.strip().splitlines()[-1]))
    for chave in ("importacao_hal_s", "extracao_portas_s", "montagem_z3_s", "resolucao_forall_s"):
        med = statistics.median(f[chave] for f in resultado["fases_hal"])
        print(f"  fase HAL {chave:<22} mediana {med:.3f} s")

    json.dump(resultado, open(args.json, "w"), indent=2)


if __name__ == "__main__":
    main()
