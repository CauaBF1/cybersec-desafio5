"""Gera a gate library do LockDown (formato HGL, versão 4 do HAL).

Uso:
    python3 gerar_hgl.py > lockdown.hgl
    python3 gerar_hgl.py --sem NAND > lockdown_sem_nand.hgl   # teste de controle

Modelo do formato: example_library.hgl, distribuída com o HAL v4.4.1.
Portas e pinos conforme o synth.v: todas têm entradas A, B e saída Y.
"""
import json
import sys

# nome da célula -> (propriedades, função booleana de Y)
PORTAS = {
    "AND":  (["combinational", "c_and"], "(A & B)"),
    "OR":   (["combinational", "c_or"],  "(A | B)"),
    "XOR":  (["combinational", "c_xor"], "(A ^ B)"),
    "NAND": (["combinational"],          "(! (A & B))"),
    "NOR":  (["combinational"],          "(! (A | B))"),
    "XNOR": (["combinational"],          "(! (A ^ B))"),
}


def pino(nome, direcao, tipo="none", funcao=None):
    """Um grupo de pinos com um único pino, como no exemplo do HAL."""
    p = {"name": nome, "direction": direcao, "type": tipo}
    if funcao is not None:
        p["function"] = funcao
    return {"name": nome, "direction": direcao, "type": tipo,
            "ascending": False, "start_index": 0, "pins": [p]}


def porta(nome, tipos, funcao):
    return {"name": nome, "types": tipos,
            "pin_groups": [pino("A", "input"), pino("B", "input"),
                           pino("Y", "output", funcao=funcao)]}


def fonte(nome, tipo, valor):
    return {"name": nome, "types": ["combinational", tipo],
            "pin_groups": [pino("O", "output", tipo, valor)]}


def gerar(omitir=()):
    celulas = [porta(n, t, f) for n, (t, f) in PORTAS.items() if n not in omitir]
    # o HAL exige uma porta de alimentação e uma de terra, mesmo sem uso no synth.v
    celulas += [fonte("GND", "ground", "0b0"), fonte("VCC", "power", "0b1")]
    return {
        "version": 4,
        "library": "LOCKDOWN_GATE_LIBRARY",
        "gate_locations": {"data_category": "generic",
                           "data_x_identifier": "X_COORDINATE",
                           "data_y_identifier": "Y_COORDINATE"},
        "cells": celulas,
    }


if __name__ == "__main__":
    omitir = tuple(sys.argv[sys.argv.index("--sem") + 1:]) if "--sem" in sys.argv else ()
    print(json.dumps(gerar(omitir), indent=4))