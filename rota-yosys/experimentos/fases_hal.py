"""Mede as fases da rota HAL + Z3 da frente 4 sem alterar o código dela.

Importa rota_hal.py e netlist_z3.py de rota-hal-smt/ e cronometra cada função
separadamente: importação no HAL, extração das portas, montagem das fórmulas Z3
e resolução do ForAll (com a enumeração das senhas). Imprime uma linha JSON.

Uso (no ambiente da frente 1): python3 fases_hal.py /caminho/para/rota-hal-smt
"""
import contextlib
import io
import json
import sys
import time

sys.path.insert(0, sys.argv[1])

import hal_py  # noqa: E402
import netlist_z3  # noqa: E402
import rota_hal  # noqa: E402

t = {}
t0 = time.perf_counter()
try:
    netlist = rota_hal.importar()
    t["importacao_hal_s"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    portas = rota_hal.portas_do_hal(netlist)
    t["extracao_portas_s"] = time.perf_counter() - t1
    del netlist
finally:
    hal_py.plugin_manager.unload_all_plugins()

t2 = time.perf_counter()
netlist_z3.construir(portas)
t["montagem_z3_s"] = time.perf_counter() - t2

t3 = time.perf_counter()
senhas = netlist_z3.resolver(portas)  # monta de novo e resolve o ForAll + enumeração
t["resolucao_forall_s"] = time.perf_counter() - t3

with contextlib.redirect_stdout(io.StringIO()):
    texto = netlist_z3.relatorio(senhas)
t["total_s"] = time.perf_counter() - t0
t["senhas"] = [f"{s:012x}" for s in senhas]
t["flag"] = f"wctf{{{texto}}}"
print(json.dumps(t))
