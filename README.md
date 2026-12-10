# LockDown — WolvCTF 2025

## Frente 1 · Ambiente e reprodução

A contribuição da frente é um ambiente de linha de comando com HAL, Yosys e Z3, mais uma verificação automatizada com uma netlist sintética. A verificação cobre a importação gate-level no HAL e uma propriedade formal verificada por Yosys, `yosys-smtbmc` e Z3. O circuito de teste implementa uma única porta XOR, com comportamento conhecido.

## Como executar

Em um computador com Docker funcionando, execute o comando abaixo na raiz desta pasta.

```bash
./reproduzir.sh
```

A primeira execução precisa de internet para baixar a imagem-base, os pacotes Debian e o código do HAL. A compilação usa quatro tarefas em paralelo por padrão. Use `BUILD_JOBS=2 ./reproduzir.sh` se a construção exceder a memória disponível. A imagem tem alvo `linux/amd64`. Em outras arquiteturas, o motor de contêiner precisa oferecer emulação para esse alvo.

O script também aceita `MOTOR_CONTAINER=podman ./reproduzir.sh` em um host com Podman configurado. A etapa de teste roda sem rede, com sistema de arquivos da imagem somente leitura e `/tmp` gravável. O contêiner é removido ao final. O código de saída indica falha se a construção ou uma verificação falhar.

### Conferir a imagem gerada

```bash
docker image ls lockdown-frente1:local
```

Se a imagem estiver disponível localmente, a listagem mostra `lockdown-frente1` com a tag `local`. O contêiner dos testes é removido quando a execução termina, por isso a lista do `docker ps` (inclusive com `-a`) fica sem essa entrada.

### Abrir um terminal no ambiente

```bash
docker run --rm -it --platform linux/amd64 --network none lockdown-frente1:local bash
```

Em outro terminal, use `docker ps` para ver o contêiner enquanto o Bash estiver aberto. Digite `exit` dentro do contêiner para encerrar a sessão.

## Versões fixadas

| Componente | Versão ou origem |
| --- | --- |
| Imagem-base | `debian:bookworm-slim`, fixada pelo digest no Dockerfile |
| HAL | `v4.4.1`, commit `50b676472ea5e7a33ce6e6284bc6356f5159d40e` |
| Yosys | `0.23`, pacote Debian `0.23-6` |
| `yosys-smtbmc` | Executável fornecido pelo mesmo pacote `yosys=0.23-6` |
| Z3 | `4.8.12`, pacotes Debian `z3`, `libz3-dev` e `python3-z3` em `4.8.12-3.1` |

O script imprime as versões instaladas e consulta qual pacote fornece `yosys-smtbmc`. As demais dependências de compilação são resolvidas pelos repositórios Debian Bookworm durante o build.

## O que a verificação confere

1. **HAL.** Os bindings Python carregam os plugins `hgl_parser`, `verilog_parser` e `z3_utils`. O HAL importa `verificacao/circuito.v` usando `example_library.hgl`, distribuída com o HAL, e confirma a instância `u_xor`. Uma consulta separada verifica o binding Python do Z3.
2. **Yosys, `yosys-smtbmc` e Z3.** O Yosys lê a mesma netlist, junta o modelo Verilog da célula e gera uma representação SMT-LIB. O script confere se o modelo tem exatamente uma asserção e pede ao `yosys-smtbmc` que a verifique com Z3. O resultado esperado é `Status: PASSED` para `y == (a != b)`, com `a` e `b` livres.

O HAL foi configurado para uso por terminal e Python. A compilação desativa a interface gráfica, a exportação GEXF e os plugins `graph_algorithm` e `netlist_preprocessing`. Os testes de importação e de verificação formal usam o circuito XOR. A execução da solução de recuperação da senha do LockDown fica fora desta entrega.

O Dockerfile cria o diretório de configurações que o instalador do HAL 4.4.1 espera mesmo em uma compilação sem GUI. O teste Python descarrega os plugins antes de encerrar para evitar a falha de segmentação observada na finalização do HAL.

## Evidências

O [registro de validação](evidencias/validacao.txt) contém as versões observadas, a saída das duas verificações e o resultado de um controle com uma asserção incorreta. Os testes foram executados no sistema de arquivos da imagem-base Debian. A construção e a execução pelo Docker ficaram pendentes por falta de acesso ao daemon local.

## Fontes

- Desafio e rotas documentadas pelo CloudLabs. [WolvCTF 2025 — LockDown](https://blog.cloudlabs.ufscar.br/sec/wolv-ctf-2025-lockdown/)
- Código e biblioteca de células de exemplo do HAL. [HAL v4.4.1](https://github.com/emsec/hal/tree/v4.4.1)
- Pacotes das ferramentas usados no ambiente. [Yosys no Debian Bookworm](https://packages.debian.org/bookworm/yosys) · [Z3 no Debian Bookworm](https://packages.debian.org/bookworm/z3)
