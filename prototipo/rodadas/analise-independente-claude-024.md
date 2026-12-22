# Analise independente | Claude | rodada 024

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-020.md`, a mais recente, registrada em `a424c34`). Limite de ancora declarado: li o texto do Gemini junto com os demais arquivos da lista; a leitura abaixo parte da arvore, do git, do pacote 024 e do resultado da Governanta, e nao usa nenhuma das quatro objecoes como premissa.

## O que existe

- Entrega: `resultado-governanta-rodada-024-provas-e56-e57-so-arquivos-novos.json` (`governanta: governanta-github`, `testes_ok: true`, `tarefa` igual a do pacote, gravado 21/12 23:00 UTC). Nao ha `resultado-muse-*` novo; o resultado e da Governanta, como na 023.
- Commit `3e1e8a0`: dois arquivos novos pedidos (`provas/aceitacao_e56_e57.py`, `testes/test_aceitacao_e56_e57.py`) e os arquivos de sistema da Governanta (`orcamento.json`, `registro-escritas.jsonl`, `ponto-rodada-024-...json`, o resultado). Nenhum arquivo existente de codigo tocado: o escopo positivo foi respeitado.
- Suite do HEAD: 789 testes, OK (rodei com `anti-surto` e `conexao-viva` instalados). A saida do resultado traz o mesmo 789 OK.
- `construido` do resultado traz tres itens: `provas/aceitacao_e56_e57.py:execucao`, `testes/test_aceitacao_e56_e57.py:10`, `testes/test_aceitacao_e56_e57.py:26`. O primeiro nao tem linha nem simbolo no formato do desenho.

## Leitura propria

1. **A prova roda e confirma E56 e E57 na arvore vigente** (`CONFIRMADO | E56 | CaminhoRepetido`, `CONFIRMADO | E57`), como o pacote previa. Os dois testes passam sem afirmar o veredito. A construcao cumpre o contrato do pacote no essencial.
2. **Desvio do contrato no codigo da prova.** O pacote manda sair 1 se algum escape se confirmar e 0 se nenhum; o arquivo termina com `sys.exit(1)` incondicional. Hoje coincide (ambos confirmam); depois da correcao do dono a prova diria `NAO CONFIRMADO` nos dois e sairia 1, indistinguivel de `NAO RODOU`. Leitura do arquivo, a reproduzir.
3. **Desvio menor:** `sys.modules['g'] = s.loader.exec_module(g)` grava `None` (o pacote mandava `sys.modules['g']=g`). Nao quebra hoje; a reproduzir.
4. **Mascaramento por excecao.** A prova do E56 rotula qualquer excecao como confirmacao e a do E57 rotula qualquer excecao como `NAO CONFIRMADO`. O contrato do pacote disse exatamente isso (nome do tipo; "senao NAO CONFIRMADO"), entao a origem do buraco e o meu pacote, nao a construcao.
5. **O teste so conta linhas.** Nao le `returncode`; o pacote pediu isso de proposito (a correcao e do dono e o teste nao pode ficar vermelho quando ela vier). Mas um script que imprime a linha e morre em seguida passa. Limite do contrato.
6. **Citacao `:execucao`.** Regras 9, 17, 18 e 19: item de `construido` cita linha do diff, ou `arquivo::simbolo#impressao`. `:execucao` e nenhuma das duas. A origem e a resposta do modelo; `prototipo/governanta_github.py::main` (e `construcao_rapida`, linhas 898-901) copia `parcial.get("construido")` sem conferir nada. Nao vi validador de `construido` no caminho da Governanta. Hipotese a reproduzir com o conferidor do kernel.
7. **E56 e E57 seguem de pe no codigo**, do dono (regra 27); disputas 91 e 92 abertas.

## O que eu atacaria

Executar a prova na arvore; mutar o alvo (stub de `planejar` que devolve recusa, que lanca `KeyError`, que lanca na P57) para medir exit code e rotulo; conferir `construido` por maquina contra o diff de `3e1e8a0`; conferir o escopo do commit; refazer cada objecao do Gemini pelo que a linha contem.
