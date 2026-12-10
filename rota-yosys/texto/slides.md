# Slides da frente 5 · roteiro para o Canva

Entram depois do slide 21 ("Validação das execuções", frente 4). O slide 22 atual do deck não tem texto (talvez seja o encerramento), então numerei os nossos como F5.1 a F5.9 para não confundir. Mantive o padrão do deck: fundo azul-escuro, título curto, uma linha de subtítulo, blocos com rótulo verde-água. O slide 20 do deck já mostra a rota Yosys de apoio da frente 4, então aqui não repito o fluxo cobertura → prova → controle, só faço referência a ele.

Cada slide tem: o texto que vai na tela, a sugestão visual e as notas de fala.

---

## Slide F5.1 · abertura da seção

**Na tela**

> WolvCTF 2025 · LockDown
> **Frente 5**
> Rota Yosys / yosys-smtbmc e comparação das rotas

**Visual:** mesmo layout das aberturas das frentes 1 e 4 (slides 6 e 16 do deck).

**Fala:** A frente 4 resolveu o LockDown com HAL e Z3. A nossa parte foi resolver de novo, por um caminho que não usa o HAL, e comparar os dois.

---

## Slide F5.2 · Do Verilog ao solver

**Na tela**

Título: Do Verilog ao solver
Subtítulo: O Yosys traduz o circuito; o yosys-smtbmc faz as perguntas

Fluxo (quatro caixas com setas):

`synth.v` + `structs.sv` + topo com a propriedade → **yosys** `read_verilog -formal` · `prep -flatten` · `write_smt2` → **modelo SMT-LIB2** → **yosys-smtbmc -s z3** → `PASSED` / `FAILED` + VCD

Dois blocos lado a lado:

| `cover (condição)` | `assert (condição)` |
| --- | --- |
| "existe entrada que torna isso verdade?" | "isso vale para toda entrada?" |
| PASSED = achou, está no VCD | PASSED = provado |

Rodapé: circuito sem relógio → um passo de BMC basta (`-t 1`)

**Visual:** o fluxo em linha, com as caixas no estilo das do slide 17 do deck (HAL → Z3).

**Fala:** O Yosys aqui não sintetiza nada. Ele lê a netlist, junta com os modelos das células e escreve o circuito em SMT-LIB2, que é a língua dos solvers. O yosys-smtbmc pega esse arquivo e faz uma de duas perguntas: com `cover`, "existe uma entrada que chega aqui?", e com `assert`, "isso vale sempre?". Como o somador não tem flip-flop, um único passo de tempo basta.

---

## Slide F5.3 · Uma gate library para as duas ferramentas

**Na tela**

Título: Uma gate library para as duas ferramentas
Subtítulo: O `structs.sv` é gerado a partir da `lockdown.hgl` da frente 2

Esquerda (HGL, trecho):

```json
{"name": "NAND", ... "function": "(! (A & B))"}
```

Seta: `celulas_da_hgl.py`

Direita (Verilog gerado):

```verilog
module NAND(input A, input B, output Y); assign Y = ~(A & B); endmodule
```

Rodapé: HAL e Yosys passam a usar a mesma definição de cada porta.

**Visual:** dois blocos de código lado a lado, seta no meio.

**Fala:** O Yosys também precisa saber o que é um NAND, e no formato dele isso é um módulo Verilog. Em vez de escrever esse arquivo à mão, como no write-up, o script lê a gate library que a frente 2 fez para o HAL e traduz cada função. Assim, se a biblioteca estiver errada, as duas rotas erram juntas e a gente percebe; se estiver certa, as duas usam exatamente a mesma coisa.

---

## Slide F5.4 · CEGIS: o solver escolhe os pares

**Na tela**

Título: CEGIS: o solver escolhe os pares
Subtítulo: Síntese guiada por contraexemplos, começando com zero pares

Laço (diagrama circular):

1. **Síntese** (`cover`): existe senha que acerta todos os pares conhecidos?
2. **Prova** (`assert`): essa senha acerta todo (a, b)?
3. **FAILED** → o VCD traz o (a, b) em que ela erra → vira um par novo → volta ao 1
4. **PASSED** → senha válida; exclui e procura outra

Termina quando a síntese não acha mais nenhuma senha: a lista de válidas está completa.

**Visual:** um círculo com as três etapas e uma saída para "senha válida". Pode ser feito com formas do Canva.

**Fala:** O problema tem um "existe" e um "para todo" juntos: existe senha tal que, para todo a e b, a soma dá certo. O smtbmc responde uma coisa de cada vez. Então a gente alterna: pede uma senha que funcione nos pares que já conhecemos e tenta provar que ela funciona sempre. Quando não funciona, o próprio solver devolve o par em que ela erra, e esse par entra na próxima rodada. Ninguém sorteia nada.

---

## Slide F5.5 · A rota rodando

**Na tela**

Título: 17 rodadas, 14 contraexemplos, 2 senhas
Subtítulo: Mesmo resultado da frente 4, sem usar o HAL

Trecho da saída (bloco de código, fonte mono pequena):

```
[ 1] senha 0x000000000000 falha em a=0x04800010 b=0x05280000
[ 2] senha 0x373ec1ebab85 falha em a=0x00000000 b=0x00000000
 ...
[13] senha 0x712fccb0630b falha em a=0x11600340 b=0x02a000c0
[14] senha 0x756f4cb0634b PROVADA para todo (a, b)
[15] senha 0x756e4c30634b PROVADA para todo (a, b)
[16] senha 0x756e4c34634b falha em a=0x7161a000 b=0x8e9ee000
[17] síntese: nenhuma senha nova com 14 amostras -> fim
```

Destaque: `0x756e4c30634b` → `unL0cK` · `0x756f4cb0634b` → `uoL\xb0cK` (não imprimível)

**Visual:** print do terminal ou bloco de código; os dois "PROVADA" em verde-água.

**Fala:** Começa com a senha zero, que obviamente erra. Em 13 rodadas a senha vai se ajustando, até que na 14 e na 15 aparecem as duas senhas que a frente 4 já tinha encontrado. Depois disso a síntese não acha mais nada, o que prova que são só essas duas. Chegar no mesmo resultado por outro parser e outra modelagem é o que dá confiança nele.

---

## Slide F5.6 · A ordem dos bits, testada no circuito

**Na tela**

Título: A ordem dos bits, testada no circuito
Subtítulo: `password[47]` é o bit mais significativo

```
011101010110111001001100001100000110001101001011
01110101 01101110 01001100 00110000 01100011 01001011
   u        n        L        0        c        K
```

| Leitura | Valor | No circuito |
| --- | --- | --- |
| correta | `0x756e4c30634b` | PASSED |
| string ao contrário | `0xd2c60c3276ae` | FAILED |
| bytes invertidos | `0x4b63304c6e75` (`Kc0Lnu`) | FAILED |
| bits invertidos em cada byte | `0xae76320cc6d2` | FAILED |

**Visual:** a string dividida em bytes com a letra embaixo; tabela pequena com PASSED em verde-água e FAILED em âmbar.

**Fala:** O circuito não sabe o que é ASCII. Quem decide qual bit vira qual letra é a convenção do enunciado: `password[47]` é o mais significativo. Para não depender só de confiar na conversão, a gente pegou as três formas mais comuns de errar essa ordem e jogou cada uma de volta no circuito. Só a leitura correta passa na prova.

---

## Slide F5.7 · Quantos pares aleatórios bastam?

**Na tela**

Título: Quantos pares aleatórios bastam?
Subtítulo: Uma síntese com N pares, depois prova. 20 sementes por N.

Imagem: `rota-yosys/texto/figuras/amostras.png`

Dois destaques abaixo do gráfico:

- Com 16 pares, como no write-up: **2 em 20** dão senha errada; entre as válidas, `uoL\xb0cK` aparece 12 vezes e `unL0cK` 6.
- Exigindo ASCII, como na rota de apoio: ainda **1 em 20** erra. Semente 2 → `}jL0cK`, que falha na prova.

**Visual:** o gráfico ocupa o slide; os destaques em dois cartões pequenos.

**Fala:** O write-up usa 16 pares sorteados e acerta. A gente quis saber se isso é garantido. Não é: com 16 pares, 10% das sementes dão uma senha que funciona nesses pares mas erra em outros. E a senha não imprimível sai mais vezes que a certa. A rota de apoio da frente 4 evita a resposta errada porque prova a senha depois, mas se a semente fosse 2 ela pararia com FAILED. O CEGIS não tem esse problema, porque os pares vêm do próprio solver.

---

## Slide F5.8 · HAL + Z3 × Yosys

**Na tela**

Título: HAL + Z3 × Yosys
Subtítulo: Mesma máquina, mesma imagem, 10 execuções (mediana)

| | HAL + Z3 | Yosys, amostragem | Yosys, CEGIS |
| --- | --- | --- | --- |
| Senhas encontradas | 2 | 1 | 2 |
| Prova que são todas | sim | não | sim |
| Depende da semente | não | sim | não |
| Tempo | 0,50 s | 2,76 s | 21,58 s |
| Chamadas ao solver | 3 | 3 | 33 |
| Linhas de código | 145 | 74 | 270 |
| Semântica das portas | escrita à mão | escrita à mão | gerada da HGL |

Rodapé: x86_64 · Yosys 0.23 · Z3 4.8.12 · HAL 4.4.1

**Visual:** tabela com a coluna "Yosys, CEGIS" destacada em verde-água.

**Fala:** Em tempo, a rota da frente 4 ganha fácil: o Z3 resolve o "para todo" em menos de 0,3 segundo. O CEGIS leva uns 21 segundos, e quase tudo isso é abrir o Yosys e o Z3 de novo 33 vezes; o solver em si pensa pouco. Em garantia, as duas rotas que provam tudo chegam nas mesmas duas senhas. A diferença de modelagem é que no HAL alguém traduz cada porta para Z3 à mão, e no Yosys a soma e as portas são Verilog e a ferramenta gera a fórmula.

---

## Slide F5.9 · O que a frente 5 acrescentou

**Na tela**

Título: O que a frente 5 acrescentou
Subtítulo: Em relação ao write-up e às outras rotas

- Rota Yosys completa sem `sby`, yices nem gomplate, que o ambiente não tem
- CEGIS: pares escolhidos pelo solver, sem sorteio, com prova de que a lista de senhas está completa
- Modelos das células gerados da gate library da frente 2
- Ordem dos bits validada no próprio circuito
- Experimento mostrando que 16 pares aleatórios nem sempre bastam
- Comparação medida das rotas na mesma máquina, em amd64

Rodapé: código e registros em `rota-yosys/` · fontes no `README.md`

**Visual:** lista simples; pode reaproveitar o layout do slide 21 do deck.

**Fala:** Resumindo o que é nosso: uma segunda rota que não depende do HAL nem de sorte, a checagem da ordem dos bits no circuito, e números de verdade para comparar as rotas. Tudo está na pasta `rota-yosys`, com o log de cada comando e das adaptações.

---

## Fontes para citar no slide final do grupo

- CloudLabs UFSCar, "WolvCTF 2025 — LockDown", 15/04/2025. https://blog.cloudlabs.ufscar.br/sec/wolv-ctf-2025-lockdown/
- Arquivos da rota Yosys do write-up: https://github.com/cloudlabs-ufscar/blog/tree/main/content/sec/wolv-ctf-2025-lockdown/smtbmc
- Yosys 0.23 e `yosys-smtbmc`: https://github.com/YosysHQ/yosys/tree/yosys-0.23/backends/smt2
- Z3 4.8.12 (pacote Debian Bookworm): https://packages.debian.org/bookworm/z3
- CEGIS: A. Solar-Lezama et al., "Combinatorial Sketching for Finite Programs", ASPLOS 2006.
