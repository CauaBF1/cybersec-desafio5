# Log da frente 5 · comandos e adaptações

Registro do que foi rodado, na ordem, e por quê. Máquina: Linux x86_64, 22 núcleos, 14 GB de RAM, Docker 29.1.3.

## 10/12/2026

### 1. Leitura do material

- Li o write-up do CloudLabs, o README da frente 1, `frente2/`, a branch `origin/frente3` e `rota-hal-smt/` (frente 4, PR #2, merge `f19b44f`).
- A frente 4 já tem uma rota Yosys de apoio em `rota-hal-smt/yosys/`: cobertura com 16 pares aleatórios (semente 2025) e restrição de ASCII imprimível, prova com `assert` e controle negativo. Ela também mostra que existem duas senhas válidas. Por isso a rota da frente 5 precisava ser outra coisa, e não uma cópia daquela.
- `synth.v` usado: `rota-hal-smt/desafio/synth.v`, SHA-256 `888a5fe16cdb856ac889488214272b8b906606be94eaf85d4411b27e643e8992`. O cabeçalho diz que foi gerado pelo Yosys 0.50; o ambiente usa o Yosys 0.23, que só lê o arquivo.

### 2. Ambiente

```bash
BUILD_JOBS=8 ./reproduzir.sh        # na raiz, script da frente 1
```

Constrói `lockdown-frente1:local` (linux/amd64) e roda a verificação da frente 1. Usei 8 tarefas em paralelo porque a máquina tem 22 núcleos. A saída completa está em `resultados/build_frente1.log`.

Decisão: não criei uma imagem própria. A comparação de tempo só é justa se as duas rotas rodarem na mesma imagem, com as mesmas versões, e a imagem da frente 1 já tem Yosys 0.23, `yosys-smtbmc` e Z3 4.8.12.

### 3. Adaptações em relação ao write-up

| Write-up | Frente 5 | Motivo |
| --- | --- | --- |
| SymbiYosys (`sby`) + `top.sby` | `yosys` → `write_smt2` → `yosys-smtbmc` chamados direto pelo Python | o ambiente do grupo não tem `sby`; o `sby` só monta essa mesma cadeia |
| solver yices | Z3 (`-s z3`) | yices não está no ambiente; Z3 é o solver fixado pela frente 1 |
| gomplate + `top.v.tmpl` | Verilog de topo gerado em `solver/yosys_smt.py` | um laço que muda a cada iteração precisa gerar o topo em tempo de execução |
| 16 pares aleatórios, um `cover` | CEGIS: síntese (`cover`) e prova (`assert`) alternadas, começando com zero pares | resultado não depende de sorte e termina com prova |
| `structs.sv` escrito à mão | gerado de `frente2/lockdown.hgl` por `solver/celulas_da_hgl.py` | HAL e Yosys passam a usar a mesma definição de cada porta |
| registradores `reg` sem driver para a senha | `(* anyconst, keep *) wire [47:0] password` | deixa explícito para o Yosys que a senha é uma constante livre, escolhida pelo solver (o `keep` está explicado no item 4) |

### 4. Primeira execução da rota

```bash
cd rota-yosys && ./reproduzir.sh
```

Falhou com `KeyError: 'password'` ao ler o VCD da primeira síntese. Motivo: na rodada 1 ainda não há nenhuma amostra, então o fio `password` não alimenta nada e o `prep` do Yosys apaga fios sem uso. Sem o fio, o VCD não traz a senha. Correção: `(* anyconst, keep *)` no fio da senha. O `keep` impede o Yosys de remover o fio.

Segunda execução: código de saída 0. O CEGIS começou sem amostras, precisou de 14 contraexemplos e 17 rodadas (33 chamadas ao `yosys-smtbmc` contando as provas) e terminou com duas senhas válidas, `0x756e4c30634b` e `0x756f4cb0634b`. É o mesmo resultado da rota HAL + Z3 da frente 4, por outro caminho. A saída completa está em `resultados/execucao_cegis.txt`.

As três leituras erradas da ordem dos bits (string ao contrário, bytes invertidos, bits invertidos dentro de cada byte) foram testadas no circuito e todas dão `FAILED` na prova.

### 5. Experimento e medições

```bash
EXECUCOES=10 ./reproduzir.sh experimentos
```

Roda de novo o CEGIS, depois o experimento de pares aleatórios (8 valores de N × 20 sementes) e a medição de tempo das três rotas, 10 execuções cada, na mesma imagem e na mesma máquina. Saída em `resultados/execucao_experimentos.txt`, dados em `resultados/amostras_aleatorias.csv` e `resultados/tempos.json`.

Resultado do experimento sem restrição de ASCII (20 sementes por N; "válida" = passou na prova com a, b livres):

| N pares | válidas | `unL0cK` | `uoL\xb0cK` | inválidas |
| --- | --- | --- | --- | --- |
| 1 a 3 | 0 | 0 | 0 | 20 |
| 4 | 2 | 0 | 2 | 18 |
| 6 | 7 | 2 | 5 | 13 |
| 8 | 13 | 2 | 11 | 7 |
| 12 | 18 | 5 | 13 | 2 |
| 16 | 18 | 6 | 12 | 2 |

Medição de tempo (mediana de 10 execuções, x86_64): HAL + Z3 0,49 s; Yosys com amostragem (apoio da frente 4) 2,81 s; Yosys CEGIS 21,69 s. No CEGIS, 11,2 s são do `yosys` (o modelo é reconstruído a cada uma das 33 chamadas) e 9,5 s do `yosys-smtbmc`.

### 6. Variante com restrição de ASCII

Acrescentei ao experimento a opção `--ascii`, com a mesma restrição que a rota de apoio da frente 4 usa (cada byte entre `0x20` e `0x7e`). Para isso `sintese()` ganhou o parâmetro `extras`.

```bash
python3 experimentos/amostras_aleatorias.py ... --ascii --csv resultados/amostras_aleatorias_ascii.csv
```

Com ASCII, a senha não imprimível some, mas ainda aparecem senhas imprimíveis erradas: 19 de 20 sementes acertam com N = 12 e com N = 16. Com N = 16, a semente 2 dá `0x7d6a4c30634b` (`}jL0cK`).

O gerador de pares do experimento é o mesmo da rota de apoio (`random.Random(semente)`, `a` e depois `b` para cada par). Para confirmar, copiei `rota-hal-smt/yosys/` e `rota-hal-smt/desafio/` para uma pasta temporária fora do repositório, troquei `SEMENTE = 2025` por `SEMENTE = 2` e rodei o `executar.sh` deles na imagem da frente 1. A cobertura achou `}jL0cK`, a prova deu `FAILED` e o script saiu com código 1. Saída em `resultados/execucao_rota_apoio_semente2.txt`. Os arquivos da frente 4 no repositório não foram alterados, e a cópia temporária foi apagada depois.

Observação: o Docker desta máquina é o pacote snap, que não enxerga o `/tmp` do host. Por isso a cópia ficou em `~/.cache`.

### 7. Bits 23 e 32

Para conferir a explicação das duas senhas, provei três variações de `unL0cK` com a função `prova()`: só o bit 23 invertido dá `FAILED` (contraexemplo a = b = 0), só o bit 32 invertido também, e os dois juntos dão `PASSED` (é a segunda senha). Saída em `resultados/execucao_bits_23_32.txt`.

### 8. Execução final

```bash
EXECUCOES=10 ./reproduzir.sh experimentos
python3 experimentos/grafico_amostras.py resultados texto/figuras/amostras.png   # no host, com matplotlib
```

Execução única com tudo (rota, experimento com e sem ASCII, medição), 11 min 16 s, código de saída 0. O CEGIS e o experimento deram exatamente os mesmos resultados das execuções anteriores. Os tempos mudaram nos centésimos: HAL + Z3 0,50 s; Yosys com amostragem 2,76 s; CEGIS 21,58 s (Yosys 11,0 s, smtbmc 9,4 s). São esses os números usados no README, nos slides e no material de estudo. O CEGIS passou a contar 270 linhas porque `yosys_smt.py` ganhou o parâmetro `extras`.
