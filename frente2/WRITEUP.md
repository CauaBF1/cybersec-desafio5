# Frente 2 · Gate-level e biblioteca de células

## 1. A netlist gate-level
O desafio fornece `synth.v`, uma netlist gerada pelo Yosys: um somador de 32 bits
(`add(a, b, password, c)`) já sintetizado em portas lógicas. Ela tem 213 portas de
6 tipos (XOR 91, NAND 64, AND 27, XNOR 20, OR 8, NOR 3), todas com entradas `A`, `B`
e saída `Y`, e é puramente combinacional (sem registradores). Exemplo de instância:

```verilog
NAND _133_ (.A(a[12]), .B(b[12]), .Y(_130_));
```

## 2. A gate library
O arquivo `synth.v` só diz *quais* portas existem e como se ligam, mas não diz o que
cada uma faz. Quem diz isso é a gate library (formato HGL do HAL): para cada tipo de
célula ela define o nome, os pinos, a direção de cada pino e a função booleana da saída.
Para o NAND:

- pinos: `A` e `B` (entrada), `Y` (saída)
- função: `Y = !(A & B)`

O arquivo `lockdown.hgl` define as 6 portas do `synth.v` mais `VCC` e `GND`.

## 3. Por que o HAL precisa dela
Sem a função booleana, cada célula é uma caixa preta: o HAL consegue montar o grafo,
mas não consegue gerar tabelas-verdade, simular trechos do circuito nem montar as
equações para o solver SMT. A rota SMT (frente 4) depende disso.

## 4. Por que a biblioteca de exemplo não serve
A `example_library.hgl` que acompanha o HAL usa outros nomes de pino (`I0`, `I1`, `O`)
e de célula (`AND2`, `OR2` em vez de `AND`, `OR`) e não tem `NAND`, `NOR` nem `XNOR`.
Os nomes de célula e de pino precisam bater exatamente com os do `synth.v`.
Também é preciso manter `VCC` e `GND`: o HAL exige uma porta de alimentação e uma de
terra na representação interna, mesmo sem uso no `synth.v`.

## 5. Como foi construída e validada
O script `gerar_hgl.py` gera o `lockdown.hgl` a partir de uma tabela com as 6 portas
e suas funções, seguindo a estrutura do exemplo do HAL. O `importar_netlist.py` importa
o `synth.v` com essa biblioteca e conta as portas por tipo.

- Resultado: 213 portas importadas, com as contagens acima.
- Controle: com `--sem NAND` a importação falha com
  `failed to find gate type 'NAND' in gate library`.

Avisos do log, sem impacto: `could not parse compiler directives` (vem da linha
`include "structs.sv"` do `synth.v`, ignorada pelo parser) e `failed to load locations`
(a netlist não tem coordenadas de posicionamento).

## Como reproduzir
```bash
python3 frente2/gerar_hgl.py > frente2/lockdown.hgl
docker run --rm --platform linux/amd64 --network none \
  -v "$PWD/frente2:/app/frente2:ro" lockdown-frente1:local \
  python3 /app/frente2/importar_netlist.py /app/frente2/synth.v /app/frente2/lockdown.hgl
```

## Fontes
- WolvCTF 2025 — LockDown (CloudLabs UFSCar):
  https://blog.cloudlabs.ufscar.br/sec/wolv-ctf-2025-lockdown/
- HAL v4.4.1 (`example_library.hgl` como modelo do formato HGL):
  https://github.com/emsec/hal/tree/v4.4.1