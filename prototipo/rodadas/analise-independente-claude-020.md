# Analise independente | Claude | rodada 020

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-016.md`, commit `08164c0`). Limite de ancora declarado: li o texto do Gemini ao abrir a pasta, antes de escrever isto; a leitura abaixo parte so da arvore, do git, do estado e dos resultados da Muse, e nao usa nenhuma das tres objecoes como premissa.

## O que existe

- O dono fundiu o PR 22 (`621db1a`), que reverte a construcao `5ef29b0` (rodada 019). Nenhuma construcao nova da Muse veio depois: o pacote `rodada-020-provas-de-aceitacao-e26-a-e30-so-arquivo-novo` segue sem resultado.
- A arvore de codigo do HEAD nao e a base julgada `0e38263`. Os arquivos que conferi (`prototipo/biblioteca.py`, `disputas.py`, `motor.py`, `juiz.py`, `kernel/evidence.py`, `kernel/__init__.py`, `prototipo/erros.py` e cinco testes) tem o hash de `bb61916`, a primeira tentativa reprovada, e nao o de `0e38263`. A reversao repetiu o erro da regra 26: devolveu "o commit anterior", nao a ultima arvore julgada. Em codigo, o HEAD e a mesma arvore que ataquei na rodada 018.
- A suite do HEAD (`python3 -I -m unittest discover -s testes -t .`) roda 181 testes e falha em 9 falhas e 43 erros; a base roda 184 e passa. O comando de `dados.pre_condicao_do_dono` do pacote 020 nao serve mais como esta: manda `git rm` de `erros.py` e `prototipo/escopo_positivo.py`, que o HEAD ja nao tem (o `git rm` aborta o comando inteiro).
- `prototipo/executora_github.py` voltou ao conteudo de `43d9f6f` (tem `main`, `construir`, `chamar_modelo`). O fluxo `.github/workflows/executora.yml` continua empurrando com `git add -A` sem ler `testes_ok` (E43 do dono, aberto).
- O `resultado-muse-semente-bootstrap-001.json` e do dia 19/12 e e de outra semente plantada pelo dono. Nao responde a nenhum pacote da semente-001.

## Leitura propria: onde a construcao e fraca

1. A suite vermelha sobre a arvore atual e a mesma falha E32. Ela e do HEAD, nao da Muse.
2. A executora (que agora existe de novo) so barra dois caminhos, por `startswith`: `validar_caminhos` compara a string crua com `".github/workflows/"` e `"kernel/porteiro.py"`. Eu esperaria que `./kernel/porteiro.py` ou `kernel//porteiro.py` passassem, porque o teste olha o texto e o sistema de arquivos normaliza o caminho. Quem decide o conteudo e um modelo.
3. A executora nao tem nenhuma checagem contra `dados.escopo_positivo.arquivos` do pacote: o "escreva um unico arquivo novo" do pacote 020 vive so na instrucao em texto. O Porteiro (`kernel/porteiro.py::registrar_escrita`) valida a origem, nao os caminhos.
4. `gravar_resultado_e_registrar` nao grava o campo `tarefa` no resultado (so o nome do arquivo carrega a tarefa), e `kernel/watchdog.py::pacote_pendente` fecha a pendencia pelo nome do arquivo (E36 da 018, nunca fechado).
5. O pacote 020 manda criar `provas/aceitacao_e26_a_e30.py` contra "a base restaurada". Sobre a arvore atual, a maior parte das provas cairia em `NAO RODOU`: o pacote pressupoe uma pre-condicao que o dono nao cumpriu.

## O que espero provar e o que nao espero

- Espero: suite vermelha (E32 sobre a arvore atual), caminhos protegidos passando com `./` e `//`, escrita real num arquivo do Porteiro por esse caminho, executora sem barreira de escopo, `tarefa` ausente do resultado, fluxo sem trava de `testes_ok`, comando da pre-condicao quebrado no HEAD.
- Nao espero: falta de `main` na executora (ela tem), resultado "fantasma" da Muse para a tarefa 020 (nao ha), erro de importacao do `kernel` quando rodo do jeito certo (a falha de importacao que vi sob `-I` a partir da raiz e artefato do `-I`, regra 22).
