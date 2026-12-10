"""Funções de apoio da rota Yosys: gera Verilog, chama yosys e yosys-smtbmc, lê o VCD.

Fluxo de cada consulta ao solver:
    synth.v + structs.sv (células) + um módulo de topo com a propriedade
      -> yosys: read_verilog -formal; prep; write_smt2   (modelo SMT-LIB2)
      -> yosys-smtbmc -s z3                                (resolve)
      -> Status: PASSED / FAILED  e, quando há testemunha, um VCD

Duas consultas são usadas:
  * sintese(amostras, excluidas): existe senha que faça c == a + b em todas as
    amostras (a, b) e que seja diferente das excluídas?  -> `cover`
  * prova(senha): com essa senha fixa, c == a + b vale para TODO (a, b)?  -> `assert`
"""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

LARG_AB = 32
LARG_SENHA = 48

YOSYS = os.environ.get("YOSYS", "yosys")
SMTBMC = os.environ.get("SMTBMC", "yosys-smtbmc")


class Ambiente:
    """Diretório temporário com structs.sv e caminho do synth.v."""

    def __init__(self, synth, structs_sv):
        self.synth = Path(synth).resolve()
        self.dir = Path(tempfile.mkdtemp(prefix="rota-yosys-"))
        # synth.v faz `include "structs.sv"; o yosys acha o arquivo via -I.
        (self.dir / "structs.sv").write_text(structs_sv)
        self.contador = 0
        self.tempos = {"yosys": 0.0, "smtbmc": 0.0, "chamadas": 0}

    def _rodar(self, chave, cmd):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.tempos[chave] += time.perf_counter() - t0
        return r

    def consultar(self, topo, verilog_topo, cover):
        """Gera o SMT2 do topo e roda o yosys-smtbmc. Devolve (passou, vcd|None, saída)."""
        self.contador += 1
        n = self.contador
        v = self.dir / f"{topo}_{n}.v"
        smt2 = self.dir / f"{topo}_{n}.smt2"
        vcd = self.dir / f"{topo}_{n}.vcd"
        v.write_text(verilog_topo)
        script = (f"read_verilog -formal -I {self.dir} {self.synth} {v}; "
                  f"prep -top {topo} -flatten; write_smt2 -wires {smt2}")
        r = self._rodar("yosys", [YOSYS, "-Q", "-q", "-p", script])
        if r.returncode != 0:
            raise RuntimeError(f"yosys falhou:\n{r.stdout}\n{r.stderr}")

        cmd = [SMTBMC, "-s", "z3", "-t", "1", "--noprogress", "--dump-vcd", str(vcd)]
        if cover:
            cmd.insert(1, "-c")
        r = self._rodar("smtbmc", cmd + [str(smt2)])
        self.tempos["chamadas"] += 1
        status = re.search(r"Status: (PASSED|FAILED)", r.stdout)
        if not status:
            raise RuntimeError(f"yosys-smtbmc sem status:\n{r.stdout}\n{r.stderr}")
        return status.group(1) == "PASSED", (vcd if vcd.exists() else None), r.stdout

    # ------------------------------------------------------------------
    def sintese(self, amostras, excluidas=(), extras=()):
        """Procura uma senha consistente com as amostras. Devolve int ou None.

        `extras` são condições Verilog adicionais sobre `password` (ex.: bytes ASCII).
        """
        # keep: sem amostras a senha não alimenta nada e o Yosys apagaria o fio,
        # que então sumiria do VCD.
        linhas = ["module sintese();",
                  f"    (* anyconst, keep *) wire [{LARG_SENHA - 1}:0] password;"]
        condicoes = ["1'b1"]
        for i, (a, b) in enumerate(amostras):
            linhas += [f"    wire [{LARG_AB - 1}:0] c{i};",
                       f"    add dut{i}(.a(32'h{a:08x}), .b(32'h{b:08x}), "
                       f".password(password), .c(c{i}));"]
            condicoes.append(f"(c{i} == 32'h{(a + b) % 2**32:08x})")
        condicoes += [f"(password != 48'h{s:012x})" for s in excluidas]
        condicoes += list(extras)
        linhas += ["    always @* cover (" + " && ".join(condicoes) + ");", "endmodule", ""]
        passou, vcd, _ = self.consultar("sintese", "\n".join(linhas), cover=True)
        if not passou:
            return None
        return int(ler_vcd(vcd)["password"], 2)

    def prova(self, senha):
        """Prova c == a + b para todo (a, b). Devolve None se vale, ou o contraexemplo (a, b)."""
        topo = f"""module prova(input [{LARG_AB - 1}:0] a, input [{LARG_AB - 1}:0] b);
    wire [{LARG_AB - 1}:0] c;
    add dut(.a(a), .b(b), .password(48'h{senha:012x}), .c(c));
    always @* assert (c == a + b);
endmodule
"""
        passou, vcd, _ = self.consultar("prova", topo, cover=False)
        if passou:
            return None
        sinais = ler_vcd(vcd)
        return int(sinais["a"], 2), int(sinais["b"], 2)


def ler_vcd(caminho):
    """Lê um VCD e devolve {nome_curto: último valor em binário (MSB primeiro)}.

    No VCD, um vetor aparece como `b0111... id`, com o bit mais significativo à
    esquerda. Para password, o primeiro caractere é password[47].
    Só os sinais do módulo de topo entram (os internos do `add` ficam de fora).
    """
    larguras, nomes, valores = {}, {}, {}
    escopo = []
    for linha in Path(caminho).read_text().splitlines():
        p = linha.split()
        if not p:
            continue
        if p[0] == "$scope":
            escopo.append(p[2])
        elif p[0] == "$upscope":
            escopo.pop()
        elif p[0] == "$var" and len(escopo) == 1:
            larguras[p[3]] = int(p[2])
            nomes[p[3]] = p[4]
        elif p[0].startswith("b") and len(p) == 2 and p[1] in nomes:
            valores[p[1]] = p[0][1:]
        elif len(p) == 1 and p[0][:1] in "01xz" and p[0][1:] in nomes:
            valores[p[0][1:]] = p[0][0]
    saida = {}
    for ident, nome in nomes.items():
        if ident in valores:
            # o VCD omite zeros à esquerda; completa até a largura declarada
            saida[nome] = valores[ident].rjust(larguras[ident], "0")
    return saida
