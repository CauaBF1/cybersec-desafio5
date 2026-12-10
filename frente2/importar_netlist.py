from collections import Counter
from pathlib import Path
import sys

import hal_py

netlist_path, lib_path = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()

try:
    hal_py.plugin_manager.load_all_plugins()
    netlist = hal_py.NetlistFactory.load_netlist(netlist_path, lib_path)
    if netlist is None:
        raise SystemExit("Falha ao importar: célula desconhecida na biblioteca?")

    contagem = Counter(g.type.name for g in netlist.get_gates())
    for tipo, n in sorted(contagem.items()):
        print(f"{tipo}: {n}")
    print(f"Total: {sum(contagem.values())} portas")
    del netlist
finally:
    hal_py.plugin_manager.unload_all_plugins()