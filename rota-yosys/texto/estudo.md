# LockDown do começo ao fim · material de estudo

Este é o meu resumo para defender o trabalho inteiro, não só a frente 5. Segue a ordem da apresentação: o desafio, a netlist, a gate library, a análise estrutural, a rota HAL + Z3, a rota Yosys e a comparação. No fim tem uma lista de perguntas que acho que o professor pode fazer, com a resposta que eu daria.

## 1. O desafio

O enunciado do WolvCTF 2025 diz, mais ou menos: "estou tentando usar este somador, mas não descubro que senha faz ele funcionar". Vem um único arquivo, `synth.v`, com o módulo `add(a, b, password, c)`:

- `a` e `b`: entradas de 32 bits;
- `password`: entrada de 48 bits;
- `c`: saída de 32 bits.

Com a senha certa, `c = a + b` (módulo 2³², ou seja, o carry do bit 31 é descartado). Com qualquer outra, o circuito erra a soma para pelo menos um par (a, b). A flag é `wctf{...}` com a senha em ASCII, e o enunciado fixa a convenção: `password[47]` é o bit mais significativo. 48 bits dão 6 bytes, então a senha tem 6 caracteres. A resposta é `unL0cK`.

## 2. Netlist gate-level

Uma netlist é a descrição de um circuito como uma lista de componentes e das ligações entre eles. "Gate-level" quer dizer que os componentes são portas lógicas, e não operações de alto nível como `+`. Quem escreve hardware em Verilog normalmente escreve `assign c = a + b;`. A síntese (aqui feita pelo Yosys 0.50, segundo o cabeçalho do arquivo) transforma isso em portas.

No `synth.v`, cada linha de instância tem o tipo da porta, o nome da instância e as ligações:

```verilog
NAND _133_ (.A(a[12]), .B(b[12]), .Y(_130_));
```

Leitura: existe uma porta NAND chamada `_133_`; a entrada A está ligada ao fio `a[12]`, a entrada B a `b[12]` e a saída Y ao fio interno `_130_`.

Números do `synth.v` (frentes 2 e 4):

| Tipo | Quantidade |
| --- | --- |
| XOR | 91 |
| NAND | 64 |
| AND | 27 |
| XNOR | 20 |
| OR | 8 |
| NOR | 3 |
| total | 213 |

O circuito é puramente combinacional: não tem flip-flop, não tem relógio. A saída depende só das entradas naquele instante. Isso importa mais adiante, porque é por isso que o `yosys-smtbmc` só precisa de um passo de tempo.

As 48 portas que recebem a senha se chamam `_lock0_` a `_lock47_`. Cada bit de `password` entra em exatamente uma XOR, e a saída dessa XOR volta para dentro do somador (em 9 casos vai direto para um bit de `c`). Uma XOR com um bit da senha é um inversor controlado: se o bit é 0, o sinal passa igual; se é 1, passa invertido. A trava funciona assim: algumas XORs foram colocadas em pontos do somador onde o sinal original precisa ser invertido de volta, e outras onde ele precisa passar intacto. Só a combinação certa de bits deixa a soma correta.

## 3. Gate library (biblioteca de células)

O `synth.v` diz quais portas existem e como se ligam, mas não diz o que cada uma faz. O nome "NAND" não significa nada para uma ferramenta até alguém definir que a célula NAND tem entradas A e B, saída Y e função `Y = !(A & B)`. Essa definição fica na gate library.

No HAL o formato é HGL (um JSON). A frente 2 escreveu `frente2/gerar_hgl.py`, que gera `frente2/lockdown.hgl` com as 6 portas do desafio mais `VCC` e `GND`. Detalhes que podem cair na prova oral:

- A `example_library.hgl` que vem com o HAL não serve: os pinos se chamam `I0`, `I1`, `O`, as células se chamam `AND2`, `OR2`, e não existem NAND, NOR nem XNOR. Os nomes precisam bater exatamente com os do `synth.v`.
- Sem a biblioteca, o HAL nem importa a netlist: a importação falha com `failed to find gate type 'NAND'` (a frente 2 tem esse teste de controle, `--sem NAND`).
- `VCC` e `GND` entram porque o HAL exige uma célula de alimentação e uma de terra, mesmo que a netlist não use.

O Yosys tem a mesma necessidade, em outro formato: ele precisa de um módulo Verilog por célula (`module NAND(input A, input B, output Y); assign Y = ~(A & B); endmodule`). No write-up esse arquivo se chama `structs.sv`, e o próprio `synth.v` começa com `` `include "structs.sv" ``. Na frente 5 eu gero esse arquivo automaticamente a partir da `lockdown.hgl`, para que as duas ferramentas usem a mesma definição.

## 4. Por que olhar o circuito não basta (frente 3)

A frente 3 mediu o cone lógico de cada bit de saída, isto é, todas as portas que influenciam aquele bit, andando de trás para frente até as entradas.

- `c[3]` depende de 11 portas e de nenhum bit da senha. Dá para seguir à mão (a frente 3 fez isso).
- `c[8]` já depende de 39 portas e 8 bits da senha.
- `c[31]` depende de 160 portas, com profundidade 77 e 37 bits da senha.

Mesmo sabendo exatamente onde a senha entra (são as `_lockN_`), saber o valor de cada bit exigiria entender o papel de cada XOR dentro de uma cadeia de carry com dezenas de níveis. E não há atalho por força bruta: são 2⁴⁸ ≈ 2,8 × 10¹⁴ senhas, e para cada uma seria preciso testar 2⁶⁴ pares (a, b) para ter certeza. Por isso a solução passa a ser: escrever o que o circuito precisa satisfazer e deixar um solver achar a senha.

## 5. De circuito a fórmula: SAT e SMT

Cada porta é uma equação booleana. `NAND _133_ (.A(a[12]), .B(b[12]), .Y(_130_))` vira `_130_ = ¬(a12 ∧ b12)`. Juntando as 213 equações, cada bit de `c` vira uma fórmula em função dos bits de `a`, `b` e `password`.

- **SAT** é o problema de achar valores para variáveis booleanas que tornem uma fórmula verdadeira.
- **SMT** (satisfiability modulo theories) é SAT com "teorias" a mais, como inteiros, vetores de bits (bitvectors) e arrays. Com a teoria de bitvectors dá para escrever `c == a + b` com 32 bits direto, sem descrever o somador à mão: o solver sabe o que é soma em 32 bits.
- **Z3** é o solver SMT da Microsoft Research que o grupo usa (versão 4.8.12). Ele responde `sat` (achou valores, e devolve um modelo), `unsat` (provou que não existem) ou `unknown`.

A restrição do LockDown é:

> existe `password` tal que, para todo `a` e todo `b`, `circuito(a, b, password) == a + b`.

Isso tem dois quantificadores: ∃ (existe) do lado de fora e ∀ (para todo) do lado de dentro. É aí que as rotas se diferenciam:

- Um solver SMT "puro" responde naturalmente perguntas do tipo "existe?". Para "para todo", o truque é negar: "c == a + b vale para todo (a, b)" é o mesmo que "não existe (a, b) com c ≠ a + b". Se o solver diz `unsat` para "existe (a, b) com c ≠ a + b", está provado.
- Com os dois quantificadores juntos (∃∀), ou o solver tem suporte a quantificadores (o Z3 tem, é o que a frente 4 usa com `z3.ForAll`), ou a gente alterna perguntas "existe" e "para todo", que é o CEGIS da frente 5.

## 6. Rota HAL + Z3 (frente 4)

1. O HAL importa o `synth.v` usando a `lockdown.hgl`.
2. Uma análise estrutural no HAL confirma 213 portas e que cada bit de `password` alimenta exatamente uma XOR.
3. A lista de portas extraída do HAL vira fórmulas Z3 (`netlist_z3.py`, um `lambda` por tipo de porta).
4. O solver recebe `ForAll([a, b], c == a + b)` com `password` livre. Cada resposta `sat` dá uma senha; a frente 4 acrescenta `password != senha` e pergunta de novo, até dar `unsat`. Assim enumera todas.

Resultado: duas senhas válidas, `0x756e4c30634b` (`unL0cK`) e `0x756f4cb0634b` (`uoL\xb0cK`). Elas diferem nos bits 23 e 32 ao mesmo tempo. Só a primeira é ASCII imprimível, então é a flag. O write-up do CloudLabs não menciona a segunda.

Observação que vale saber: a frente 4 usa o HAL para importar e percorrer a netlist, mas monta as fórmulas com código próprio em Z3. O write-up usa a API SMT do próprio HAL (`get_subgraph_function`, `hal_py.SMT.Solver`) com 16 pares aleatórios.

## 7. O que o Yosys e o yosys-smtbmc fazem

**Yosys** é um framework aberto de síntese de Verilog. Aqui ele não sintetiza nada; ele lê o Verilog e traduz para uma linguagem que o solver entende. Os comandos usados:

- `read_verilog -formal -I <dir> synth.v topo.v`: lê a netlist e o módulo de topo. `-formal` habilita `assert`, `assume` e `cover`. `-I` diz onde procurar o `structs.sv` do `include`.
- `prep -top <topo> -flatten`: escolhe o módulo de topo, resolve a hierarquia e achata tudo num módulo só (as 213 instâncias de célula viram expressões).
- `write_smt2 -wires`: escreve o modelo em SMT-LIB2, o formato de texto padrão dos solvers SMT. `-wires` mantém os fios com nome, o que permite ler os valores depois.

**yosys-smtbmc** é um script Python que vem no pacote do Yosys. Ele lê esse arquivo SMT-LIB2, conversa com um solver (aqui Z3, `-s z3`) e faz BMC (bounded model checking): desdobra o circuito por `t` passos de relógio e procura uma execução que viole um `assert` ou que alcance um `cover`. Como o LockDown não tem relógio, um passo basta (`-t 1`).

- `assert (propriedade)`: o smtbmc procura um contraexemplo. `PASSED` quer dizer que não existe entrada que viole a propriedade (prova). `FAILED` quer dizer que achou uma, e ela fica no VCD.
- `cover (condição)` (com a opção `-c`): o smtbmc procura uma entrada que torne a condição verdadeira. `PASSED` quer dizer que achou, e ela fica no VCD.
- `(* anyconst *)`: atributo que diz ao Yosys que aquele fio é uma constante livre, escolhida pelo solver. É como a senha entra na síntese.
- VCD (value change dump): formato de texto de forma de onda. O smtbmc escreve nele os valores da execução encontrada. Vetores aparecem como `b0111...`, com o bit mais significativo à esquerda.

O write-up usa o SymbiYosys (`sby`), que é um orquestrador: ele lê um arquivo `.sby`, chama o Yosys, gera o SMT-LIB2 e chama o `yosys-smtbmc` (no caso dele, com o solver yices). O ambiente do grupo não tem `sby` nem yices, então a gente chama as duas ferramentas direto, com Z3.

## 8. A rota da frente 5: CEGIS

CEGIS é sigla de *counterexample-guided inductive synthesis*: síntese guiada por contraexemplos. A ideia resolve exatamente o problema ∃∀ usando só perguntas "existe?".

1. **Síntese** (`cover`): "existe uma senha que faz `c == a + b` em todos os pares (a, b) que eu já conheço?" Na primeira rodada não conheço nenhum par, então qualquer senha serve.
2. **Prova** (`assert`): "com essa senha fixa, `c == a + b` para todo (a, b)?" Se der `PASSED`, a senha é válida.
3. Se der `FAILED`, o VCD traz um par (a, b) em que a senha erra. Esse par entra na lista e volto ao passo 1.

Cada contraexemplo elimina, de uma vez, todas as senhas que erram naquele par. Para enumerar todas as senhas, depois de achar uma válida eu a excluo da síntese (`password != ...`) e continuo. Quando a síntese diz que não existe mais senha, está provado que a lista está completa: toda senha válida acerta qualquer par, então, se nenhuma senha nova acerta os pares que tenho, não existe senha válida nova.

Diferenças em relação ao que já existia:

- O write-up usa 16 pares aleatórios e confia que é suficiente; não prova nada no final.
- A rota Yosys de apoio da frente 4 usa 16 pares aleatórios com semente fixa e restringe a senha a ASCII imprimível antes de procurar, e depois prova. Ela acha `unL0cK`, mas por construção não enxerga a segunda senha.
- O CEGIS não sorteia nada e não supõe ASCII. Os pares usados são os que o próprio solver mostra serem necessários.

## 9. Ordem dos bits

A senha é um vetor `password[47:0]`. Escrito como texto, o primeiro caractere é `password[47]` (MSB) e o último é `password[0]` (LSB). Os bytes saem de 8 em 8 a partir da esquerda: `password[47:40]` é o primeiro caractere.

```
password[47:0] = 011101010110111001001100001100000110001101001011
  password[47:40] = 01110101 = 0x75 = 'u'
  password[39:32] = 01101110 = 0x6e = 'n'
  password[31:24] = 01001100 = 0x4c = 'L'
  password[23:16] = 00110000 = 0x30 = '0'
  password[15:8]  = 01100011 = 0x63 = 'c'
  password[7:0]   = 01001011 = 0x4b = 'K'
```

Por que isso importa: o circuito não sabe nada de ASCII. Quem liga bits a caracteres é a convenção. Se alguém ler a string ao contrário (`password[0]` como MSB) ou inverter os bytes, obtém outro número de 48 bits. A frente 5 testa essas leituras erradas no próprio circuito, e todas fazem a prova falhar. Isso mostra que a ordem usada na conversão é a mesma que o circuito espera.

Em Python: `int(s, 2).to_bytes(6, "big")`. O `"big"` diz que o primeiro byte é o mais significativo.

## 10. O que a frente 5 mediu

Tudo rodou nesta máquina (x86_64), na imagem da frente 1, 10 vezes por rota.

| | HAL + Z3 | Yosys, amostragem (apoio) | Yosys, CEGIS |
| --- | --- | --- | --- |
| Senhas encontradas | 2 | 1 (impõe ASCII) | 2 |
| Prova que são todas | sim | não | sim |
| Depende da semente | não | sim | não |
| Tempo (mediana) | 0,50 s | 2,76 s | 21,58 s |
| Chamadas ao solver | 3 | 3 | 33 |
| Linhas de código | 145 | 74 | 270 |

O que eu preciso saber explicar sobre esses números:

- **Por que o HAL + Z3 é tão rápido.** O circuito é pequeno (213 portas, 112 bits de entrada) e o Z3 trata o `ForAll` sozinho, por dentro. A importação no HAL leva 10 ms; o `ForAll` com a enumeração, 0,27 s.
- **Por que o CEGIS é lento.** São 33 chamadas, e cada uma abre o Yosys, relê o `synth.v`, achata o circuito (na rodada 14 já são 14 cópias do somador), escreve o SMT-LIB2 e inicia um Z3 novo. São 11,0 s de Yosys e 9,4 s de smtbmc. Dá para acelerar mantendo um solver aberto e só acrescentando restrições, mas aí sai do fluxo padrão do `yosys-smtbmc`.
- **Linhas de código.** 105 das 270 linhas do CEGIS são o gerador de células a partir do HGL (com parser próprio). O laço em si e as consultas ao Yosys são umas 140.
- **Experimento de amostragem.** Com 16 pares sorteados, 2 em 20 sínteses dão uma senha errada, que acerta aqueles 16 pares e erra em outros. Exigindo ASCII, ainda sobra 1 em 20: a semente 2 dá `}jL0cK`. A rota de apoio da frente 4 usa o mesmo gerador de pares; com `SEMENTE = 2` ela para com `FAILED` no passo de prova. A prova impede que a resposta errada passe, mas a rota não se recupera.

## 11. Perguntas prováveis

### Sobre o desafio e a netlist

**O que é uma netlist gate-level?**
É a descrição do circuito como uma lista de portas lógicas e dos fios entre elas. No `synth.v` cada linha é uma instância, tipo `NAND _133_ (.A(a[12]), .B(b[12]), .Y(_130_))`: o tipo da porta, o nome da instância e a que fio cada pino está ligado.

**De onde veio essa netlist?**
Alguém escreveu um somador em Verilog com uma trava e passou pela síntese do Yosys (o cabeçalho do arquivo diz Yosys 0.50). A síntese trocou o `+` por 213 portas. Os nomes das XORs da trava sobraram como `_lockN_`.

**Por que o circuito não tem flip-flops e por que isso importa?**
É um somador combinacional: a saída depende só das entradas do momento. Por isso o BMC só precisa de um passo (`-t 1`) e não há estado para considerar.

**Como a senha trava a soma?**
Cada bit da senha entra numa XOR que está no meio do somador. XOR com 0 deixa o sinal passar; XOR com 1 inverte. Algumas dessas XORs foram colocadas onde o sinal precisa ser invertido para a soma dar certo e outras onde não pode ser. Só uma combinação certa de bits funciona (na verdade duas, porque os bits 23 e 32 se compensam).

**Por que existem duas senhas?**
Os bits 23 e 32 podem ser trocados juntos. Testei no circuito: inverter só o bit 23, ou só o 32, já erra a soma com a = b = 0; inverter os dois passa na prova (`resultados/execucao_bits_23_32.txt`). Ou seja, os dois efeitos se cancelam. Não demonstrei à mão por qual caminho do circuito isso acontece; o que está provado pelo solver é que essas duas senhas funcionam e nenhuma outra.

### Sobre a gate library (frente 2)

**O que é a gate library e por que o HAL precisa dela?**
É o arquivo que diz o que cada tipo de célula faz: pinos, direção e função booleana. Sem ela o HAL só vê caixas pretas com nomes. Ele nem consegue importar o `synth.v`, porque não acha o tipo `NAND`.

**Por que não usar a `example_library.hgl` do HAL?**
Ela usa outros nomes de pino (`I0`, `I1`, `O`) e de célula (`AND2`, `OR2`) e não tem NAND, NOR nem XNOR. Os nomes precisam bater exatamente com os do `synth.v`.

**Por que `VCC` e `GND` estão na biblioteca se o circuito não usa?**
O HAL exige uma célula de alimentação e uma de terra na representação interna.

**E o Yosys, precisa de gate library?**
Precisa, no formato dele: um módulo Verilog por célula (`structs.sv`). Na frente 5 esse arquivo é gerado a partir da mesma `lockdown.hgl`.

### Sobre a análise estrutural (frente 3)

**Até onde dá para resolver olhando o circuito?**
Os bits baixos dá: `c[3]` depende de 11 portas e de nenhum bit da senha. A partir de `c[9]` o cone passa de 45 portas e 10 bits da senha, e `c[31]` chega a 160 portas e profundidade 77.

**Saber onde a senha entra não basta?**
Não. A gente sabe que cada bit entra numa XOR `_lockN_`, mas o valor do bit depende do papel daquela XOR dentro da cadeia de carry, e o bit `password[N]` não corresponde ao bit `c[N]`. `_lock1_`, por exemplo, só afeta saídas a partir de `c[22]`.

**E força bruta?**
São 2⁴⁸ senhas, cerca de 2,8 × 10¹⁴. Pior: para ter certeza de que uma senha está certa seria preciso testar 2⁶⁴ pares (a, b). O solver faz isso simbolicamente, sem enumerar.

### Sobre SMT e a rota HAL + Z3 (frente 4)

**Qual a diferença entre SAT e SMT?**
SAT procura valores para variáveis booleanas que tornem uma fórmula verdadeira. SMT acrescenta teorias, como a de vetores de bits, que permite escrever `c == a + b` em 32 bits sem descrever o somador.

**Como foi formulada a restrição?**
Cada porta vira uma equação Z3, a saída `c` vira um vetor de 32 bits, e a restrição é `ForAll([a, b], c == a + b)` com `password` livre. Depois de cada senha encontrada, a frente 4 acrescenta `password != senha` e pergunta de novo, até `unsat`.

**Por que o write-up deu senha errada na primeira tentativa?**
Ele usou um par (a, b) só. Com um par, o solver acha qualquer senha que acerte aquele par, e existem muitas. O experimento da frente 5 mostra que, com até 3 pares, nenhuma das 20 sínteses deu senha válida.

**A frente 4 usou a API SMT do HAL?**
Não. Ela usa o HAL para importar e percorrer a netlist e escreve as fórmulas em Z3 com código próprio. O write-up usa `get_subgraph_function` e `hal_py.SMT.Solver`, do próprio HAL.

### Sobre o Yosys e a frente 5

**O que o Yosys faz nessa rota?**
Ele lê o `synth.v` com os modelos das células e um módulo de topo com a propriedade, achata a hierarquia e escreve o circuito em SMT-LIB2. Não otimiza nem sintetiza nada de interesse.

**O que é o yosys-smtbmc?**
Um script que vem com o Yosys. Ele lê o SMT-LIB2, conversa com um solver (aqui o Z3) e faz bounded model checking: procura uma execução de até `t` passos que viole um `assert` ou alcance um `cover`. Se acha, escreve a execução num VCD.

**Qual a diferença entre `cover` e `assert`?**
`cover` pergunta se existe uma entrada que torna a condição verdadeira (PASSED = existe). `assert` pergunta se a condição vale para toda entrada (PASSED = vale; FAILED = achou contraexemplo).

**Por que não dá para fazer tudo com um `assert` só?**
Porque a pergunta tem dois quantificadores: existe senha, para todo (a, b). Um `assert` com a senha livre perguntaria "para toda senha e todo (a, b)", o que é falso. Um `cover` com tudo livre perguntaria "existe senha e existe (a, b)", que é fácil demais. O CEGIS alterna os dois.

**O que é CEGIS?**
Counterexample-guided inductive synthesis. Acha uma candidata que funciona nos exemplos conhecidos, tenta provar que funciona sempre e, se não funciona, usa o contraexemplo como exemplo novo. A ideia vem da síntese de programas (Solar-Lezama, 2006).

**Por que o CEGIS termina?**
Cada contraexemplo elimina a senha atual e qualquer outra que erre naquele par. Como há um número finito de senhas, uma hora sobra só o que é válido. Na prática foram 14 pares.

**Como você sabe que não existe uma terceira senha?**
Quando a síntese diz que nenhuma senha, fora as duas já aceitas, acerta os 14 pares, acabou. Toda senha válida acertaria esses pares (acerta todos), então não existe uma terceira. A rota HAL + Z3 chega no mesmo resultado por outro caminho.

**Por que `anyconst` e `keep` no fio da senha?**
`anyconst` diz ao Yosys que o fio é uma constante escolhida pelo solver. `keep` impede que o Yosys apague o fio quando ele ainda não alimenta nada, o que acontece na primeira rodada, sem nenhum par. Sem o `keep`, a senha sumia do VCD; foi um erro que apareceu na primeira execução.

**Por que vocês não usaram o `sby` como o write-up?**
O ambiente do grupo não tem `sby`, yices nem gomplate. O `sby` só monta a cadeia `yosys` → `write_smt2` → `yosys-smtbmc`, e a gente chama essa cadeia direto, com Z3, que é o solver fixado pela frente 1.

**O CEGIS é bem mais lento que o HAL + Z3. Então ele é pior?**
Para este circuito, em tempo, sim (são umas 43 vezes). O tempo vai quase todo em abrir o Yosys e o Z3 33 vezes. O que a rota traz é outro parser e outra modelagem chegando no mesmo resultado, sem depender de sorteio.

**Se as duas rotas usam Z3, elas são independentes mesmo?**
O solver é o mesmo, mas quem descreve o circuito para ele não é. Na rota HAL, o parser é o do HAL e as fórmulas das portas foram escritas em Python. Na rota Yosys, o parser e a tradução são do Yosys. Um erro de leitura da netlist ou de modelagem de uma porta teria que acontecer igual nas duas para passar.

### Sobre a ordem dos bits

**Por que a ordem dos bits importa?**
O circuito só vê 48 fios. Transformar isso em texto depende de decidir qual fio é o bit mais significativo e onde começa cada byte. O enunciado fixa `password[47]` como MSB. Lendo ao contrário sai lixo (`0xd2c60c3276ae`); invertendo os bytes sai `Kc0Lnu`.

**Como vocês validaram a conversão?**
De dois jeitos. A ida e volta (`de_ascii(para_ascii(x)) == x`) confere. E as três leituras erradas foram colocadas de volta no circuito como senha: todas dão FAILED na prova, só a leitura correta dá PASSED.

**Como o VCD representa a senha?**
Como `b011101...` seguido de um identificador, com o bit mais significativo à esquerda. Então o primeiro caractere do VCD é `password[47]`, igual à convenção do enunciado. O VCD omite zeros à esquerda, e o script completa até 48 bits.

### Sobre o ambiente (frente 1)

**Por que Docker?**
Para todo mundo rodar com as mesmas versões (Debian Bookworm fixado por digest, HAL 4.4.1 num commit fixo, Yosys 0.23-6, Z3 4.8.12-3.1) e sem rede durante a execução.

**O HAL é compilado na imagem? Quanto tempo leva?**
Sim, a partir do código do commit `50b67647`. Nesta máquina, com 8 tarefas em paralelo, a construção mais a verificação levaram 6 min 34 s.

**A execução da frente 4 foi em arm64. Vocês repetiram em amd64?**
Sim. A medição da frente 5 rodou as rotas da frente 4 em x86_64, 10 vezes, todas com a flag `wctf{unL0cK}`.
