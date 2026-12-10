# Frente 5 · Rota Yosys / yosys-smtbmc e comparação das rotas

A frente 5 resolve o LockDown com Yosys, `yosys-smtbmc` e Z3, sem HAL, e compara essa rota com a rota HAL + Z3 da frente 4. A rota é um laço CEGIS (síntese guiada por contraexemplos): começa sem nenhum par (a, b), pede ao solver uma senha, tenta provar que ela soma certo para toda entrada e, quando a prova falha, usa o contraexemplo como novo par. O laço não sorteia nada, não supõe que a senha seja ASCII e termina provando que achou todas as senhas válidas.

## Como executar

Com a imagem da frente 1 (`lockdown-frente1:local`), dentro de `rota-yosys/`:

```bash
./reproduzir.sh
```

O script monta o repositório somente leitura, sem rede, e só `rota-yosys/resultados/` fica gravável. Se a imagem não existir, ele a constrói com o Dockerfile da frente 1. Para rodar também o experimento de amostras e a medição de tempo das rotas (uns 11 minutos):

```bash
EXECUCOES=10 ./reproduzir.sh experimentos
```

## Arquivos

| Arquivo | Função |
| --- | --- |
| `solver/celulas_da_hgl.py` | Lê `frente2/lockdown.hgl` e gera o `structs.sv` com um módulo Verilog por célula. Tem um parser próprio das funções booleanas do HGL e imprime a tabela-verdade de cada célula. |
| `solver/yosys_smt.py` | Monta o Verilog de topo, chama `yosys` (`read_verilog -formal`, `prep -flatten`, `write_smt2`) e `yosys-smtbmc -s z3`, e lê o VCD. Tem as duas consultas do laço: `sintese()` (`cover`) e `prova()` (`assert`). |
| `solver/cegis.py` | O laço CEGIS, a escolha da senha imprimível, a conversão para ASCII e os controles de ordem dos bits. |
| `solver/conversao.py` | Conversão bit-string → ASCII com `password[47]` como MSB e as três leituras erradas usadas nos controles. |
| `experimentos/amostras_aleatorias.py` | Uma única síntese com N pares aleatórios, seguida de prova. Mede quantos pares bastam. `--ascii` repete com a restrição de ASCII da rota de apoio da frente 4. |
| `experimentos/medir_tempos.py`, `experimentos/fases_hal.py` | Tempo de ponta a ponta das três rotas e tempo por fase da rota HAL, sem alterar o código da frente 4. |
| `resultados/` | Saídas das execuções, CSV, JSON e o [log de comandos e adaptações](resultados/LOG.md). |
| `texto/` | Roteiro dos slides e material de estudo. |

## Como a rota funciona

O problema é "existe senha tal que, para todo (a, b), c == a + b". O `yosys-smtbmc` responde dois tipos de pergunta: "existe uma entrada que alcança este `cover`?" e "este `assert` vale para toda entrada?". O CEGIS junta as duas:

1. **Síntese.** Um módulo de topo instancia uma cópia de `add` por par conhecido, todas com a mesma senha, marcada como `(* anyconst, keep *) wire [47:0] password`. Um `cover` exige `c == a + b` em todas as cópias e `password` diferente das senhas já aceitas. Se o `cover` é alcançado, a senha sai do VCD.
2. **Prova.** Outro módulo fixa essa senha, deixa `a` e `b` livres e afirma `assert (c == a + b)`. `PASSED` quer dizer que a senha vale para toda entrada.
3. **Contraexemplo.** Se a prova dá `FAILED`, o VCD traz um (a, b) em que a senha erra. Esse par entra na síntese seguinte.

O laço acaba quando a síntese não acha mais nenhuma senha. Toda senha válida acerta qualquer par, então nenhuma senha válida pode ter ficado de fora.

Como o circuito é combinacional, basta um passo de BMC (`-t 1`).

## Resultado

Execução em `linux/amd64` (x86_64), Yosys 0.23, Z3 4.8.12, imagem da frente 1:

- 17 rodadas, 14 contraexemplos, 33 chamadas ao `yosys-smtbmc`.
- Duas senhas válidas: `0x756e4c30634b` (`unL0cK`) e `0x756f4cb0634b` (`uoL\xb0cK`). É o mesmo resultado da frente 4, obtido por outra ferramenta e sem o HAL.
- Só `unL0cK` é ASCII imprimível. Flag: `wctf{unL0cK}`.

Conversão, com `password[47]` como bit mais significativo:

```
password[47:0] = 011101010110111001001100001100000110001101001011
  password[47:40] = 01110101 = 0x75 = 'u'
  password[39:32] = 01101110 = 0x6e = 'n'
  password[31:24] = 01001100 = 0x4c = 'L'
  password[23:16] = 00110000 = 0x30 = '0'
  password[15:8]  = 01100011 = 0x63 = 'c'
  password[7:0]   = 01001011 = 0x4b = 'K'
```

A conversão foi validada no próprio circuito. A ida e volta `de_ascii(para_ascii(x)) == x` confere, e as três leituras erradas da mesma senha falham na prova:

| Leitura | Valor | Prova |
| --- | --- | --- |
| correta (MSB = `password[47]`) | `0x756e4c30634b` | PASSED |
| string ao contrário (`password[0]` como MSB) | `0xd2c60c3276ae` | FAILED |
| bytes invertidos (little-endian) | `0x4b63304c6e75` (`Kc0Lnu`) | FAILED |
| bits invertidos dentro de cada byte | `0xae76320cc6d2` | FAILED |

## Experimento: quantos pares aleatórios bastam?

O write-up do CloudLabs usa 16 pares aleatórios e conta que a primeira tentativa, com um par só, deu senha errada. Para medir isso, para cada N foram feitas 20 sínteses (sementes 0 a 19) com N pares aleatórios, e cada senha encontrada foi provada depois.

| N | sem restrição: válidas / 20 | só `unL0cK` | com ASCII: válidas / 20 |
| --- | --- | --- | --- |
| 1, 2, 3 | 0 | 0 | 0 |
| 4 | 2 | 0 | 4 |
| 6 | 7 | 2 | 11 |
| 8 | 13 | 2 | 14 |
| 12 | 18 | 5 | 19 |
| 16 | 18 | 6 | 19 |

- Com 16 pares e sem restrição, 2 das 20 sínteses dão senha errada. Das válidas, a não imprimível aparece duas vezes mais que `unL0cK`. Sem uma prova no fim, a amostragem pode entregar uma flag errada.
- Com a restrição de ASCII, ainda sobra 1 em 20. Com a semente 2, a cobertura acha `}jL0cK` (`0x7d6a4c30634b`). A rota de apoio da frente 4 usa o mesmo gerador de pares, e uma cópia dela com `SEMENTE = 2` para no passo de prova com `FAILED` (`resultados/execucao_rota_apoio_semente2.txt`). A prova impede uma resposta errada, mas a rota não continua sozinha. Com a semente 2025, que é a que está no repositório, ela acerta.

## Comparação das rotas

Mesma máquina (x86_64, 22 núcleos), mesma imagem, 10 execuções de ponta a ponta por rota, cada uma num processo novo dentro de um único contêiner:

| | HAL + Z3 (frente 4) | Yosys com amostragem (apoio, frente 4) | Yosys CEGIS (frente 5) |
| --- | --- | --- | --- |
| Resultado | 2 senhas, `wctf{unL0cK}` | 1 senha, `wctf{unL0cK}` | 2 senhas, `wctf{unL0cK}` |
| Como trata o "para todo (a, b)" | `z3.ForAll` direto | 16 pares aleatórios, depois prova com `assert` | contraexemplos do próprio solver, prova a cada senha |
| Prova que a lista de senhas está completa | sim | não (impõe ASCII antes) | sim |
| Depende da semente | não | sim | não |
| Tempo (mediana) | 0,50 s | 2,76 s | 21,58 s |
| Chamadas ao solver | 3 `check()` | 3 `yosys-smtbmc` | 33 `yosys-smtbmc` |
| Linhas de código | 145 | 74 | 270 (105 só do gerador de células) |
| Quem define o que cada porta faz | `lambda` em Python escrito à mão | `structs.sv` escrito à mão | gerado da `lockdown.hgl` da frente 2 |
| Ferramentas que precisam estar instaladas | HAL compilado + Z3 | Yosys + Z3 | Yosys + Z3 |

Tempo por fase na rota HAL (mediana): importação no HAL 0,010 s, extração das portas 0,004 s, montagem das fórmulas 0,022 s, `ForAll` com enumeração 0,274 s. No CEGIS, 11,0 s dos 21,6 s vão para o `yosys` e 9,4 s para o `yosys-smtbmc`.

Leitura dos números:

- **Tempo.** A rota HAL + Z3 é a mais rápida com folga. O Z3 resolve o `ForAll` deste circuito em menos de 0,3 s. O CEGIS é lento porque cada uma das 33 chamadas abre de novo o Yosys, relê o `synth.v`, achata o circuito, escreve o SMT-LIB2 e inicia um Z3 novo. Isso dá uns 0,6 s por chamada, e quase nada desse tempo é o solver pensando. Para um circuito deste tamanho, os três tempos são pequenos.
- **Esforço de modelagem.** Na rota HAL + Z3, quem escreve o código traduz cada tipo de porta para Z3 e monta a soma à mão. Na rota Yosys, a semântica vem do próprio Verilog: `c == a + b` é escrito como Verilog e o Yosys gera o SMT-LIB2. O trabalho passa a ser escrever módulos de topo com `cover` e `assert` e ler o VCD. O CEGIS tem mais linhas porque inclui o gerador de células a partir do HGL e os controles de ordem de bits.
- **Garantia.** As duas rotas que provam tudo (HAL + `ForAll` e CEGIS) dão a mesma resposta: exatamente duas senhas. A amostragem sozinha não dá garantia, como mostra o experimento.
- **Independência.** A rota HAL usa o parser de Verilog do HAL e fórmulas escritas à mão. O CEGIS usa o parser e a semântica do Yosys, e o Z3 só recebe o SMT-LIB2 gerado. Como as duas concordam, um erro de modelagem em uma delas teria que se repetir na outra para passar despercebido.

## Adaptações e limites

- O write-up roda o `yosys-smtbmc` via SymbiYosys (`sby`) com o solver yices e gera o topo com gomplate. O ambiente do grupo não tem `sby`, yices nem gomplate. Aqui o `yosys` e o `yosys-smtbmc` são chamados direto pelo Python, com Z3, que é a cadeia que o `sby` monta por baixo.
- O fio da senha precisa de `keep`. Na primeira rodada ainda não há pares, a senha não alimenta nada e o Yosys apagaria o fio.
- Cada chamada refaz o modelo do zero. Um uso incremental do solver (manter o Z3 aberto e só acrescentar restrições) deixaria o CEGIS bem mais rápido, mas sairia do fluxo padrão do `yosys-smtbmc`.
- O `synth.v` foi gerado pelo Yosys 0.50 e lido aqui pelo 0.23. A netlist só usa instâncias de célula e fios, e a leitura não deu erro. O que mostra que a leitura está certa é o resultado: as mesmas duas senhas da rota HAL, que usa outro parser.
- A escolha entre as duas senhas válidas usa um critério de fora do circuito (a flag é texto). O circuito aceita as duas.

## Fontes

- Desafio, `synth.v` e rotas originais: [WolvCTF 2025 — LockDown, CloudLabs UFSCar](https://blog.cloudlabs.ufscar.br/sec/wolv-ctf-2025-lockdown/) (15/04/2025). Os arquivos auxiliares da rota Yosys do write-up estão em [cloudlabs-ufscar/blog, `smtbmc/`](https://github.com/cloudlabs-ufscar/blog/tree/main/content/sec/wolv-ctf-2025-lockdown/smtbmc).
- Ambiente: frente 1 deste repositório (`Dockerfile`, Yosys 0.23-6, Z3 4.8.12-3.1, HAL v4.4.1 `50b67647`).
- Gate library: frente 2, `frente2/lockdown.hgl`.
- Rota HAL + Z3 e rota Yosys de apoio: frente 4, `rota-hal-smt/` (merge `f19b44f`). Usadas só para comparação, sem alteração.
- Yosys e `yosys-smtbmc`: [documentação do Yosys](https://yosyshq.readthedocs.io/projects/yosys/en/latest/) e [`yosys-smtbmc` no repositório do Yosys](https://github.com/YosysHQ/yosys/tree/yosys-0.23/backends/smt2).
- CEGIS: A. Solar-Lezama et al., "Combinatorial Sketching for Finite Programs", ASPLOS 2006.
