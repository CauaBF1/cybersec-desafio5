"""Gera os modelos Verilog das células a partir da gate library do HAL (formato HGL).

O synth.v só instancia células (AND, NAND, XOR...). Para o Yosys entender o que
cada uma faz, ele precisa de um módulo Verilog por célula. Em vez de escrever esses
módulos à mão, este script lê a mesma gate library que o HAL usa
(frente2/lockdown.hgl) e traduz a função booleana de cada pino de saída.
Assim as duas rotas usam exatamente a mesma definição de cada porta.

Uso:
    python3 celulas_da_hgl.py LIB.hgl > structs.sv
    python3 celulas_da_hgl.py LIB.hgl --tabela      # tabela-verdade de cada célula
"""
import json
import re
import sys
from itertools import product

# Tokens aceitos numa função HGL: identificadores, constantes 0b0/0b1,
# operadores ! & ^ | e parênteses.
_TOKEN = re.compile(r"\s*(0b[01]|[A-Za-z_]\w*|[!&^|()])")


def tokens(texto):
    pos, saida = 0, []
    texto = texto.strip()
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m:
            raise ValueError(f"símbolo inesperado em {texto!r}, posição {pos}")
        saida.append(m.group(1))
        pos = m.end()
    return saida


class Expr:
    """Árvore de uma função booleana. Precedência: ! > & > ^ > | (igual ao Verilog)."""

    def __init__(self, op, *filhos):
        self.op, self.filhos = op, filhos

    def verilog(self):
        if self.op == "var":
            return self.filhos[0]
        if self.op == "const":
            return f"1'b{self.filhos[0]}"
        if self.op == "!":
            return f"~{self.filhos[0].verilog()}"
        a, b = self.filhos
        return f"({a.verilog()} {self.op} {b.verilog()})"

    def avaliar(self, valores):
        if self.op == "var":
            return valores[self.filhos[0]]
        if self.op == "const":
            return int(self.filhos[0])
        if self.op == "!":
            return 1 - self.filhos[0].avaliar(valores)
        a, b = (f.avaliar(valores) for f in self.filhos)
        return {"&": a & b, "^": a ^ b, "|": a | b}[self.op]


def analisar(texto):
    """Parser descendente recursivo; recusa qualquer coisa fora da gramática."""
    toks = tokens(texto)
    pos = 0

    def olhar():
        return toks[pos] if pos < len(toks) else None

    def consumir(esperado=None):
        nonlocal pos
        t = olhar()
        if t is None or (esperado and t != esperado):
            raise ValueError(f"esperava {esperado or 'algo'} em {texto!r}")
        pos += 1
        return t

    def binario(nivel):
        ops = ["|", "^", "&"]
        if nivel == len(ops):
            return unario()
        esq = binario(nivel + 1)
        while olhar() == ops[nivel]:
            consumir()
            esq = Expr(ops[nivel], esq, binario(nivel + 1))
        return esq

    def unario():
        t = olhar()
        if t == "!":
            consumir()
            return Expr("!", unario())
        if t == "(":
            consumir("(")
            e = binario(0)
            consumir(")")
            return e
        t = consumir()
        if t.startswith("0b"):
            return Expr("const", t[2])
        return Expr("var", t)

    arvore = binario(0)
    if pos != len(toks):
        raise ValueError(f"sobrou {toks[pos:]} em {texto!r}")
    return arvore


def celulas(caminho_hgl):
    """Devolve [(nome, entradas, {saida: Expr})] para cada célula da biblioteca."""
    lib = json.load(open(caminho_hgl, encoding="utf-8"))
    saida = []
    for c in lib["cells"]:
        pinos = [p for g in c["pin_groups"] for p in g["pins"]]
        entradas = [p["name"] for p in pinos if p["direction"] == "input"]
        funcoes = {p["name"]: analisar(p["function"])
                   for p in pinos if p["direction"] == "output"}
        saida.append((c["name"], entradas, funcoes))
    return saida


def verilog(caminho_hgl):
    linhas = [f"// Gerado por celulas_da_hgl.py a partir de {caminho_hgl}. Não editar à mão."]
    for nome, entradas, funcoes in celulas(caminho_hgl):
        portas = [f"input {e}" for e in entradas] + [f"output {s}" for s in funcoes]
        corpo = " ".join(f"assign {s} = {f.verilog()};" for s, f in funcoes.items())
        linhas.append(f"module {nome}({', '.join(portas)}); {corpo} endmodule")
    return "\n".join(linhas) + "\n"


def tabela(caminho_hgl):
    for nome, entradas, funcoes in celulas(caminho_hgl):
        for s, f in funcoes.items():
            valores = [f.avaliar(dict(zip(entradas, v)))
                       for v in product((0, 1), repeat=len(entradas))]
            cab = "".join(entradas) or "-"
            print(f"{nome:<5} {s} = {f.verilog():<14} entradas {cab}: "
                  f"{' '.join(map(str, valores))}")


if __name__ == "__main__":
    if "--tabela" in sys.argv:
        tabela(sys.argv[1])
    else:
        sys.stdout.write(verilog(sys.argv[1]))
