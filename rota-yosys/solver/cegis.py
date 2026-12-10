"""Rota Yosys do LockDown por CEGIS (síntese guiada por contraexemplos).

O problema é "existe senha tal que, para todo (a, b), c == a + b". O
yosys-smtbmc responde bem perguntas de um tipo só: "existe?" (cover) ou "vale
sempre?" (assert). O laço abaixo alterna as duas:

  1. síntese: acha uma senha que funcione para as amostras (a, b) já conhecidas;
  2. prova:   fixa essa senha e pergunta se c == a + b vale para todo (a, b);
  3. se a prova falhar, o solver devolve um (a, b) em que a senha erra.
     Esse par vira uma nova amostra e o laço volta ao passo 1.

Começa sem nenhuma amostra. Quando uma senha passa na prova, ela entra na lista de
válidas e é excluída da síntese, para procurar outras. O laço termina quando a
síntese não acha mais senha nenhuma. Como toda senha válida satisfaz qualquer
amostra, isso prova que a lista de válidas está completa.

Uso: python3 cegis.py --synth synth.v --hgl lockdown.hgl [--json saida.json]
"""
import argparse
import json
import time

import celulas_da_hgl
import conversao
from yosys_smt import Ambiente


def imprimivel(valor):
    return all(0x20 <= x <= 0x7E for x in valor.to_bytes(6, "big"))


def cegis(amb, limite=200):
    amostras, validas, passos = [], [], []
    while len(passos) < limite:
        senha = amb.sintese(amostras, validas)
        if senha is None:
            passos.append({"sintese": None})
            print(f"[{len(passos):>2}] síntese: nenhuma senha nova com {len(amostras)} amostras -> fim")
            return amostras, validas, passos
        contra = amb.prova(senha)
        passos.append({"sintese": senha, "contraexemplo": contra})
        if contra is None:
            validas.append(senha)
            print(f"[{len(passos):>2}] senha 0x{senha:012x} PROVADA para todo (a, b)")
        else:
            a, b = contra
            amostras.append(contra)
            print(f"[{len(passos):>2}] senha 0x{senha:012x} falha em a=0x{a:08x} b=0x{b:08x}"
                  f" -> nova amostra ({len(amostras)})")
    raise SystemExit(f"CEGIS não convergiu em {limite} passos")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synth", required=True)
    ap.add_argument("--hgl", required=True)
    ap.add_argument("--json", help="grava o resultado e os tempos neste arquivo")
    args = ap.parse_args()

    t0 = time.perf_counter()
    amb = Ambiente(args.synth, celulas_da_hgl.verilog(args.hgl))
    amostras, validas, passos = cegis(amb)
    t_cegis = time.perf_counter() - t0
    tempos = dict(amb.tempos)  # só o laço; os controles abaixo não entram na medição

    print(f"\n{len(validas)} senha(s) válida(s), {len(amostras)} amostra(s) usada(s), "
          f"{tempos['chamadas']} chamadas ao yosys-smtbmc")
    for v in validas:
        print(f"  0x{v:012x}  {v.to_bytes(6, 'big')!r}" + ("  <- ASCII imprimível" if imprimivel(v) else ""))

    candidatas = [v for v in validas if imprimivel(v)]
    if len(candidatas) != 1:
        raise SystemExit(f"{len(candidatas)} candidatas imprimíveis; escolha manual")
    senha = candidatas[0]

    print("\nConversão bit-string -> ASCII (password[47] é o MSB):")
    print(conversao.mostrar(senha))
    texto = conversao.para_ascii(senha)
    assert conversao.de_ascii(texto) == senha, "ida e volta da conversão não bate"

    print("\nLeituras erradas da mesma senha, cada uma testada no circuito:")
    controles = {}
    for nome, valor in conversao.leituras_erradas(senha).items():
        contra = amb.prova(valor)
        controles[nome] = {"valor": f"{valor:012x}", "passa": contra is None}
        print(f"  {nome:<44} 0x{valor:012x} {valor.to_bytes(6, 'big')!r:<30}"
              f" -> {'PASSA' if contra is None else 'FALHA'}")
        if contra is None:
            raise SystemExit("uma leitura errada também passou; a conversão não está validada")

    print(f"\nflag: wctf{{{texto}}}")
    print(f"tempo do CEGIS: {t_cegis:.2f} s (yosys {tempos['yosys']:.2f} s, "
          f"yosys-smtbmc {tempos['smtbmc']:.2f} s)")

    if args.json:
        json.dump({
            "validas": [f"{v:012x}" for v in validas],
            "amostras": [[f"{a:08x}", f"{b:08x}"] for a, b in amostras],
            "passos": len(passos),
            "flag": f"wctf{{{texto}}}",
            "controles_ordem_bits": controles,
            "tempo_cegis_s": t_cegis,
            "tempo_yosys_s": tempos["yosys"],
            "tempo_smtbmc_s": tempos["smtbmc"],
        }, open(args.json, "w"), indent=2)


if __name__ == "__main__":
    main()
