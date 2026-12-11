# Comparação manual × automática

## 1. Rastreio manual de `c[3]` (feito sem o script)

Método: procurar no `synth.v` a célula cuja saída `.Y(...)` é o sinal e repetir para cada entrada da célula, até chegar em `a[i]` e `b[i]`. Foram 8 buscas no arquivo, uma por sinal intermediário.

| Célula | Tipo | Entradas | Saída | Papel (interpretado) |
|---|---|---|---|---|
| `_285_` | XOR | `_022_`, `_023_` | `c[3]` | soma do bit 3: `p3 ^ carry` |
| `_159_` | XOR | `a[3]`, `b[3]` | `_023_` | `p3 = a3 ^ b3` |
| `_158_` | NAND | `_014_`, `_021_` | `_022_` | carry para o bit 3 (`g2 \| c2·p2`) |
| `_150_` | NAND | `a[2]`, `b[2]` | `_014_` | `~g2` |
| `_157_` | NAND | `_019_`, `_020_` | `_021_` | `~(c2 · p2)` |
| `_156_` | XOR | `a[2]`, `b[2]` | `_020_` | `p2` |
| `_155_` | NAND | `_015_`, `_018_` | `_019_` | carry para o bit 2 (`g1 \| g0·p1`) |
| `_151_` | NAND | `a[1]`, `b[1]` | `_015_` | `~g1` |
| `_154_` | NAND | `_016_`, `_017_` | `_018_` | `~(g0 · p1)` |
| `_152_` | AND | `a[0]`, `b[0]` | `_016_` | `g0 = a0 · b0` |
| `_153_` | XOR | `a[1]`, `b[1]` | `_017_` | `p1` |

Resultado: **11 células**, entradas `a[0..3]` e `b[0..3]`, **nenhum bit de senha**.

Conferência com o automático: `python estrutura.py ../synth.v --cone "c[3]"` retorna 11 células e as mesmas 8 entradas. O rastreio manual bateu.

Conclusão desse rastreio: o `c[3]` é `a3 ^ b3 ^ carry`, ou seja, uma soma comum. Os bits baixos não mostram a senha.

Dificuldade observada: os nomes `_NNN_` não indicam o papel de cada célula. A interpretação da coluna "Papel" só foi possível depois de montar a cadeia inteira. O NAND de NANDs implementa o OR do carry, e isso não é óbvio na leitura.

## 2. Até onde a inspeção manual vai e onde deixa de ser viável

Os números vêm de `tabela.md` (gerada por `tabela.py` a partir do `synth.v`). Os limites entre as zonas são uma proposta baseada no tamanho do cone e na profundidade. As medições humanas da seção 2 servem para confirmá-los ou ajustá-los.

| Zona | Saídas | Células no cone | Profundidade | Bits da senha | Inspeção manual |
|---|---|---|---|---|---|
| **A** | `c[0]` a `c[3]` | 2 a 11 | 2 a 6 | 0 a 1 | **Viável.** Cabe na cabeça, e dá para reconhecer `a ^ b ^ carry` e o OR do carry feito de NANDs. |
| **B** | `c[4]` a `c[8]` | 16 a 39 | 8 a 20 | 1 a 8 | **No limite.** Dá para rastrear com papel e cuidado, mas a senha começa a entrar e a leitura fica lenta. |
| **C** | `c[9]` a `c[31]` | 45 a 160 | 23 a 77 | 10 a 37 | **Inviável.** Passa de 40 células e 20 níveis, e já depende de 10 ou mais bits da senha. |

### Por que a inspeção manual falha

1. **Tamanho do cone.** O cone cresce de 2 para 160 células e a profundidade chega a 77 níveis de carry. Ninguém acompanha isso sem se perder.
2. **A senha entra de forma irregular.** Os 48 `_lockN_` são XORs entre `password[N]` e um sinal intermediário do somador, e a saída de cada um volta para dentro dele.
   - O bit `password[N]` não corresponde ao bit `c[N]`. `_lock0_` afeta 28 saídas, e a menor é `c[4]`. `_lock1_` só afeta saídas a partir de `c[22]`.
   - `_lock45_` sai direto em `c[19]`.
   - Não há padrão regular para reconhecer, então a pessoa tem que seguir cada fio.
3. **Os nomes não ajudam.** Os `_NNN_` não dizem o papel da célula. Os `_lockN_` ajudam, mas só porque o Yosys os deixou com esse nome. Sem eles, o XOR da senha seria indistinguível dos XORs do somador.
4. **Nem o cone pequeno é seguro.** `c[2]` e `c[3]` têm 0 bits de senha, mas `c[4]` já tem 1 e `c[5]` tem 4. Olhando só os primeiros bits, a pessoa acharia que o circuito é um somador comum.

### Conclusão

A inspeção manual vai até uns 4 bits com folga e uns 8 bits com esforço. Depois disso, o tamanho do cone e a entrada irregular da senha tornam o rastreio inviável. É esse limite que justifica a rota SMT da frente 4: em vez de ler o circuito, o solver resolve as restrições.

Sugestão para confirmar o limite: medir também `c[8]`, que fica no meio da zona B.
