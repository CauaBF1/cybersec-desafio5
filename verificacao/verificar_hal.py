from os import environ
from pathlib import Path

import hal_py
import z3

def verificar_importacao():
    necessarios = {"hgl_parser", "verilog_parser", "z3_utils"}
    ausentes = necessarios - set(hal_py.plugin_manager.get_plugin_names())
    if ausentes:
        raise SystemExit(f"Plugins do HAL indisponíveis ({', '.join(sorted(ausentes))})")

    biblioteca = Path(environ["HAL_BASE_PATH"]) / "share/hal/gate_libraries/example_library.hgl"
    netlist = hal_py.NetlistFactory.load_netlist(Path("circuito.v").resolve(), biblioteca)
    if netlist is None:
        raise SystemExit("Falha ao importar circuito.v com example_library.hgl")

    portas = [(gate.name, gate.type.name) for gate in netlist.get_gates()]
    del netlist
    if ("u_xor", "XOR") not in portas:
        raise SystemExit(f"Instância XOR ausente na netlist importada ({portas})")

    print(f"HAL importou u_xor (XOR) com {biblioteca.name}", flush=True)


try:
    hal_py.plugin_manager.load_all_plugins()
    verificar_importacao()
finally:
    # O HAL 4.4.1 precisa descarregar os plugins antes de o Python encerrar.
    hal_py.plugin_manager.unload_all_plugins()

solver = z3.Solver()
solver.add(z3.Xor(z3.BoolVal(False), z3.BoolVal(True)))
if solver.check() != z3.sat:
    raise SystemExit("O binding Python do Z3 falhou ao verificar XOR(0, 1)")

print(f"Plugin z3_utils carregado e Z3 Python {z3.get_version_string()} respondeu sat")
