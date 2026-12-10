#!/usr/bin/env python3
"""Frente 3 - Analise estrutural de uma netlist gate-level (Verilog).

Le uma netlist estrutural (instancias de celulas com portas nomeadas),
monta o grafo de dependencias e extrai:
  * entradas e saidas do modulo
  * contagem de celulas por tipo
  * profundidade logica (camadas) e fan-in/fan-out
  * cone logico de uma saida (ou de um bit dela)
  * arquivo Graphviz (.dot) do circuito inteiro ou do cone

So usa a biblioteca padrao do Python.

Uso:
  python estrutura.py NETLIST.v                       # resumo
  python estrutura.py NETLIST.v --cone SAIDA          # cone da saida
  python estrutura.py NETLIST.v --cone SAIDA --dot cone.dot
  python estrutura.py NETLIST.v --dot tudo.dot        # grafo completo
  dot -Tsvg cone.dot -o cone.svg                      # renderizar (Graphviz)

Convencao de portas de celula: nomes em SAIDAS_CELULA sao tratados como
saida da celula; os demais como entrada. Ajuste com --portas-saida se a
biblioteca da netlist usar outros nomes.
"""
import argparse
import re
import sys
from collections import Counter, defaultdict

SAIDAS_CELULA = {"O", "Y", "Z", "Q", "X", "OUT", "S", "SUM", "CO", "COUT"}

RE_COMENTARIO = re.compile(r"//.*?$|/\*.*?\*/", re.S | re.M)
RE_MODULO = re.compile(r"\bmodule\s+(\\?\S+?)\s*\((.*?)\)\s*;(.*?)\bendmodule", re.S)
RE_DECL = re.compile(r"\b(input|output|inout|wire)\b\s*(\[[^\]]*\])?\s*([^;]+);")
RE_INST = re.compile(r"^\s*(\\?[\w$.]+)\s+(?:#\s*\([^)]*\)\s*)?(\\?[^\s(;]+)\s*\((.*?)\)\s*;", re.S | re.M)
RE_PORTA = re.compile(r"\.(\\?[\w$]+)\s*\(\s*(.*?)\s*\)\s*(?:,|$)", re.S)
RE_ASSIGN = re.compile(r"\bassign\s+(.+?)\s*=\s*(.+?);", re.S)
PALAVRAS_RESERVADAS = {"module", "input", "output", "inout", "wire", "reg",
                       "assign", "endmodule", "parameter", "localparam"}


def expandir_sinal(texto):
    """'a[3]' -> ['a[3]']; 'a' -> ['a']; '{a, b}' -> ['a','b']."""
    texto = texto.strip()
    if texto.startswith("{") and texto.endswith("}"):
        partes = []
        for p in texto[1:-1].split(","):
            partes += expandir_sinal(p)
        return partes
    return [re.sub(r"\s+", "", texto)] if texto else []


def expandir_decl(faixa, nomes):
    """Expande declaracoes vetoriais: [3:0] x -> x[3], x[2], x[1], x[0]."""
    saida = []
    for nome in (n.strip() for n in nomes.split(",") if n.strip()):
        if faixa:
            m = re.match(r"\[\s*(\d+)\s*:\s*(\d+)\s*\]", faixa)
            if m:
                hi, lo = int(m.group(1)), int(m.group(2))
                passo = -1 if hi >= lo else 1
                saida += [f"{nome}[{i}]" for i in range(hi, lo + passo, passo)]
                continue
        saida.append(nome)
    return saida


class Netlist:
    def __init__(self):
        self.modulo = None
        self.entradas = []
        self.saidas = []
        self.celulas = {}          # nome -> (tipo, {porta: sinal})
        self.driver = {}           # sinal -> nome da celula que o produz
        self.alias = {}            # sinal -> sinal (de 'assign')

    # ------------------------------------------------------------------
    @classmethod
    def ler(cls, caminho, portas_saida=SAIDAS_CELULA):
        with open(caminho, encoding="utf-8", errors="replace") as f:
            texto = RE_COMENTARIO.sub("", f.read())
        modulos = RE_MODULO.findall(texto)
        if not modulos:
            sys.exit("Nenhum 'module' encontrado.")
        # o modulo "topo" e o ultimo com instancias (ou o ultimo do arquivo)
        nome, cabecalho, corpo = modulos[-1]
        n = cls()
        n.modulo = nome

        # estilo ANSI: "module m(input [3:0] a, output y);" -> declaracoes no cabecalho
        decl_cab = re.sub(r",\s*(?=(input|output|inout)\b)", "; ", cabecalho) + ";"
        for tipo, faixa, nomes in RE_DECL.findall(decl_cab + "\n" + corpo):
            sinais = expandir_decl(faixa, nomes)
            if tipo == "input":
                n.entradas += sinais
            elif tipo == "output":
                n.saidas += sinais

        for lhs, rhs in RE_ASSIGN.findall(corpo):
            l, r = expandir_sinal(lhs), expandir_sinal(rhs)
            if len(l) == len(r):
                n.alias.update(zip(l, r))

        for tipo, nome_inst, conteudo in RE_INST.findall(corpo):
            if tipo in PALAVRAS_RESERVADAS:
                continue
            portas = {p: expandir_sinal(s) for p, s in RE_PORTA.findall(conteudo)}
            portas = {p: s[0] for p, s in portas.items() if len(s) == 1}
            n.celulas[nome_inst] = (tipo, portas)
            for p, s in portas.items():
                if p in portas_saida:
                    n.driver[s] = nome_inst
        return n

    # ------------------------------------------------------------------
    def resolver(self, sinal):
        visto = set()
        while sinal in self.alias and sinal not in visto:
            visto.add(sinal)
            sinal = self.alias[sinal]
        return sinal

    def entradas_da_celula(self, nome, portas_saida=SAIDAS_CELULA):
        _, portas = self.celulas[nome]
        return [self.resolver(s) for p, s in portas.items() if p not in portas_saida]

    def pais(self, nome):
        """Celulas que alimentam a celula `nome`."""
        return [self.driver[s] for s in self.entradas_da_celula(nome) if s in self.driver]

    # ------------------------------------------------------------------
    def cone(self, saida):
        """Celulas e entradas primarias que influenciam `saida`."""
        saida = self.resolver(saida)
        celulas, entradas, pilha = set(), set(), [saida]
        vistos = set()
        while pilha:
            s = pilha.pop()
            if s in vistos:
                continue
            vistos.add(s)
            c = self.driver.get(s)
            if c is None:
                if s in self.entradas:
                    entradas.add(s)
                continue
            celulas.add(c)
            pilha += self.entradas_da_celula(c)
        return celulas, entradas

    def profundidades(self):
        """Nivel logico de cada celula (entradas primarias = 0)."""
        memo = {}

        def nivel(c, em_pilha=()):
            if c in memo:
                return memo[c]
            if c in em_pilha:          # laco combinacional / realimentacao
                return 0
            ps = self.pais(c)
            memo[c] = 1 + max((nivel(p, em_pilha + (c,)) for p in ps), default=0)
            return memo[c]

        sys.setrecursionlimit(max(10000, len(self.celulas) * 4))
        for c in self.celulas:
            nivel(c)
        return memo

    # ------------------------------------------------------------------
    def dot(self, celulas=None, entradas=None):
        celulas = set(self.celulas) if celulas is None else celulas
        linhas = ["digraph netlist {", "  rankdir=LR;", '  node [fontsize=10];']
        ins = set(self.entradas) if entradas is None else entradas
        for e in sorted(ins):
            linhas.append(f'  "{e}" [shape=plaintext];')
        for c in sorted(celulas):
            tipo = self.celulas[c][0]
            linhas.append(f'  "{c}" [shape=box,label="{tipo}\\n{c}"];')
        for c in sorted(celulas):
            for s in self.entradas_da_celula(c):
                origem = self.driver.get(s, s)
                if origem in celulas or origem in ins:
                    linhas.append(f'  "{origem}" -> "{c}";')
        for s in self.saidas:
            d = self.driver.get(self.resolver(s))
            if d in celulas:
                linhas.append(f'  "{s}" [shape=plaintext];')
                linhas.append(f'  "{d}" -> "{s}";')
        linhas.append("}")
        return "\n".join(linhas)


def por_barramento(sinais):
    """['a[0]','a[1]','b[0]'] -> {'a': 2, 'b': 1}"""
    c = Counter(re.sub(r"\[\d+\]$", "", x) for x in sinais)
    return dict(sorted(c.items()))


def resumo(n):
    prof = n.profundidades()
    tipos = Counter(t for t, _ in n.celulas.values())
    fanout = defaultdict(int)
    for c in n.celulas:
        for s in n.entradas_da_celula(c):
            fanout[s] += 1
    fanin = [len(n.entradas_da_celula(c)) for c in n.celulas]
    print(f"Modulo:            {n.modulo}")
    print(f"Entradas ({len(n.entradas)}):  {', '.join(n.entradas[:12])}"
          + (" ..." if len(n.entradas) > 12 else ""))
    print(f"Saidas   ({len(n.saidas)}):  {', '.join(n.saidas[:12])}"
          + (" ..." if len(n.saidas) > 12 else ""))
    print(f"Celulas:           {len(n.celulas)}")
    for t, k in tipos.most_common():
        print(f"  {t:<12} {k}")
    print(f"Profundidade max.: {max(prof.values(), default=0)}")
    if fanin:
        print(f"Fan-in medio:      {sum(fanin) / len(fanin):.2f}")
    if fanout:
        s, k = max(fanout.items(), key=lambda x: x[1])
        print(f"Maior fan-out:     {s} ({k})")
    print("\nCone por saida (celulas / entradas alcancadas):")
    for s in n.saidas[:32]:
        cs, es = n.cone(s)
        barras = ", ".join(f"{k}:{v}" for k, v in por_barramento(es).items())
        print(f"  {s:<14} {len(cs):>5} celulas, {len(es):>3} entradas ({barras})")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("netlist")
    ap.add_argument("--cone", help="sinal de saida cujo cone sera extraido")
    ap.add_argument("--dot", help="grava grafo Graphviz neste arquivo")
    ap.add_argument("--portas-saida", help="lista separada por virgula de nomes de porta de saida das celulas")
    a = ap.parse_args()

    ps = set(a.portas_saida.split(",")) if a.portas_saida else SAIDAS_CELULA
    n = Netlist.ler(a.netlist, ps)

    if a.cone:
        cs, es = n.cone(a.cone)
        print(f"Cone de {a.cone}: {len(cs)} celulas, "
              f"entradas por barramento: {por_barramento(es)}")
        if a.dot:
            open(a.dot, "w").write(n.dot(cs, es))
            print(f"Grafo gravado em {a.dot}")
    else:
        resumo(n)
        if a.dot:
            open(a.dot, "w").write(n.dot())
            print(f"\nGrafo gravado em {a.dot}")


if __name__ == "__main__":
    main()
