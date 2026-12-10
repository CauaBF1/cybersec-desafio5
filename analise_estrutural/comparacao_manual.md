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

## 2. Medições humanas (opcional)

O rastreio acima foi feito por Claude e não tem tempo humano. O roteiro de apresentação já funciona sem esta seção. Se quiserem acrescentar medições reais, preencham a tabela abaixo com cronômetro e atualizem o slide 5 do [roteiro.md](roteiro.md). Não preencham com valores estimados:

| Saída | Células no cone (script) | Quem rastreou | Tempo gasto | Células rastreadas corretamente | Erros / observações |
|---|---|---|---|---|---|
| `c[3]` | 11 | | | | |
| `c[16]` | 84 | | | | |
| `c[31]` | 160 | | | | |

Como medir:
1. Cronometrar do início do rastreio até listar todas as entradas do cone.
2. Não usar o script durante o rastreio.
3. Depois, comparar a lista com `python estrutura.py ../synth.v --cone "c[N]"` e contar quantas células faltaram ou sobraram.
4. Se desistirem antes de terminar, anotem o tempo e quantas células já tinham rastreado. Isso também vale como resultado, porque mostra o limite da inspeção manual.

Referência do automático (de `tabela.md`): `c[3]` leva menos de 0,05 ms, `c[16]` cerca de 0,12 ms e `c[31]` cerca de 0,22 ms.
