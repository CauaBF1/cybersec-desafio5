"""Conversão da senha (48 bits) para ASCII, e as leituras erradas mais comuns.

Convenção do enunciado: password[47] é o bit mais significativo (MSB) e
password[0] o menos significativo (LSB). Escrita como texto, a senha começa
por password[47]. Cada grupo de 8 bits, da esquerda para a direita, é um byte:
password[47:40] é o primeiro caractere e password[7:0] o último.
"""
LARG = 48


def bits(valor):
    """Texto binário com password[47] à esquerda."""
    return format(valor, f"0{LARG}b")


def para_ascii(valor):
    return valor.to_bytes(LARG // 8, "big").decode("ascii")


def de_ascii(texto):
    return int.from_bytes(texto.encode("ascii"), "big")


def leituras_erradas(valor):
    """As trocas de ordem que costumam aparecer, como valores de 48 bits."""
    s = bits(valor)
    return {
        "bits invertidos (password[0] lido como MSB)": int(s[::-1], 2),
        "bytes invertidos (little-endian)": int.from_bytes(valor.to_bytes(6, "big"), "little"),
        "bits invertidos dentro de cada byte": int("".join(s[i:i + 8][::-1] for i in range(0, LARG, 8)), 2),
    }


def mostrar(valor):
    s = bits(valor)
    grupos = [s[i:i + 8] for i in range(0, LARG, 8)]
    linhas = [f"password[47:0] = {s}"]
    for k, g in enumerate(grupos):
        hi = LARG - 1 - 8 * k
        linhas.append(f"  password[{hi}:{hi - 7}] = {g} = 0x{int(g, 2):02x} = {chr(int(g, 2))!r}")
    return "\n".join(linhas)
