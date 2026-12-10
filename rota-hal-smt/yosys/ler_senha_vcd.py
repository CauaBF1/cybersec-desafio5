"""Lê o valor final de `password` num VCD escrito pelo yosys-smtbmc."""
import re
import sys

texto = open(sys.argv[1]).read()
ident = re.search(r"\$var\s+\w+\s+48\s+(\S+)\s+password\b", texto).group(1)
valor = re.findall(r"^b([01xz]+) " + re.escape(ident) + r"$", texto, re.M)[-1]
print(f"{int(valor, 2):012x}")
