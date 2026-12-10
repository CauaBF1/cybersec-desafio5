"""Gera os testbenches Verilog da rota Yosys (substitui o gomplate do writeup).

  cobertura  top.v   : N cópias de `add` com (a, b) aleatórios e uma senha
                       livre compartilhada. O `cover` exige c == a + b em todas.
  prova      prova.v : `add` com a senha fixa e (a, b) livres. O `assert`
                       c == a + b vale para toda entrada se o solver disser PASSED.
"""
import random
import sys

COPIAS = 16
SEMENTE = 2025  # fixa, para a execução ser reproduzível


def cobertura():
    rng = random.Random(SEMENTE)
    linhas = ["module top();", "    (* anyconst *) wire [47:0] password;"]
    condicoes = []
    for i in range(COPIAS):
        a, b = rng.getrandbits(32), rng.getrandbits(32)
        linhas += [
            f"    wire [31:0] c{i};",
            f"    add dut{i}(.a(32'h{a:08x}), .b(32'h{b:08x}), .password(password), .c(c{i}));",
        ]
        condicoes.append(f"(c{i} == 32'h{a:08x} + 32'h{b:08x})")
    # Há duas senhas válidas (bits 23 e 32 invertidos juntos); só uma é ASCII imprimível.
    condicoes += [f"(password[{8*k+7}:{8*k}] >= 8'h20 && password[{8*k+7}:{8*k}] <= 8'h7e)"
                  for k in range(6)]
    linhas += ["    always @* cover (" + " && ".join(condicoes) + ");", "endmodule", ""]
    return "\n".join(linhas)


def prova(senha):
    return f"""module prova(input [31:0] a, input [31:0] b);
    wire [31:0] c;
    add dut(.a(a), .b(b), .password(48'h{senha:012x}), .c(c));
    always @* assert (c == a + b);
endmodule
"""


if __name__ == "__main__":
    if sys.argv[1] == "cobertura":
        sys.stdout.write(cobertura())
    else:
        sys.stdout.write(prova(int(sys.argv[2], 16)))
