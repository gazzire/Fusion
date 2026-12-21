# Analise independente | Claude | rodada 021

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-016.md`, a mais recente; nao ha 017 nem posterior). Limite de ancora declarado: o texto do Gemini estava na lista de leitura e eu o abri junto com os demais arquivos; a leitura abaixo parte da arvore, do git, do estado e do resultado da Governanta, e nao usa nenhuma das tres objecoes como premissa.

## O que existe

- Nao ha construcao nova da Muse. O unico resultado recente e `resultado-governanta-rodada-021-...json`, gravado pelo dono (`encerrado_por: dono`, "A Governanta nao construiu este resultado"). O pacote 021 foi encerrado por ordem do dono; nada a corrigir nele.
- A arvore mudou muito por mao do dono nos commits `entrada:` (`33feec4` a `5c5fdda`): `prototipo/executora_github.py` virou um alias de 23 linhas para `prototipo/governanta_github.py` (821 linhas), entraram `escopo_positivo`, `seguranca_enxuta`, `custo_guardrail`, `conjunto_escondido`, `porteira_vazio`, `engenharia_plano`, `biblioteca_ponte`, `gift_fusion/` e as duas provas `provas/aceitacao_e26_a_e30.py` e `provas/aceitacao_e45_a_e50.py`.
- A suite do HEAD (`5c5fdda`) roda 674 testes e passa. As duas provas saem 0 com NAO CONFIRMADO em todos os nove escapes (E26 a E30, E47 a E50): a arvore atual e a "arvore corrigida" do criterio de aceitacao do pacote 021. A restauracao da base que a regra 26 pedia ja nao e o assunto; o chao e outro (regra 24: nome novo).
- O estado diz `aguardando_pacote_da_rodada_de_prova` e `rodadas_limpas_seguidas: 0`; o contador esta em 16.

## Leitura propria: onde a construcao ainda e fraca

1. **O pacote que eu mesmo gravei (021) nao e executavel pela Governanta nova.** `governanta_github.py::pacote_de_engenharia` le `dados.escapes` e `dados.plano`; o pacote 021 usa `dados.escapes_a_provar` e `dados.escopo_positivo`. Espero que `planejar` recuse com `pacote_sem_tarefa` e que a Governanta grave "plano reprovado". Se for isso, e defeito de formato do meu pacote, e a regra 27 (tarefa so vale se quem executa consegue cumpri-la) se repete por outro lado.
2. **Escopo positivo do pacote vs escopo do plano.** A regra 28 diz que a executora so escreve o que o pacote lista em `dados.escopo_positivo.arquivos`. O codigo deriva o escopo de `engenharia_plano.escopo_do_plano(plano)` (arquivos das tarefas e dos testes de aceitacao), e nao le `dados.escopo_positivo`. Espero que um pacote com `escopo_positivo` estreito e `plano.tarefas` largo deixe escrever fora do primeiro.
3. **Lista de proibidos.** `validar_caminhos` recusa `.github/workflows`, `kernel`, `sentinela`, `estado.json`, `pacote-muse.json` e o desenho. Nao recusa `.git/`, `.github/actions/`, `.github/CODEOWNERS`, `prototipo/juiz.py`. So importa se o plano os listar; e limite, nao escape, enquanto o escopo do plano for a barreira.
4. **E50 (recencia) e E49/E37 (tarefa do resultado).** Espero que tenham fechado: `resultado_mais_recente` escolhe o resultado do dono de 021 e `gravar_resultado_e_registrar` recusa `tarefa` divergente.
5. **Fluxo.** `governanta.yml` roda a construcao, a barreira e so entao `git add -A`; um erro na construcao interrompe os passos seguintes, entao nao empurra. Isso pesa a favor da arvore.

## O que espero provar e o que nao espero

- Espero: item 1 confirmado; item 2 confirmado ou nao, conforme o plano derive o escopo; item 3 so como limite.
- Nao espero: falha das provas E26 a E30 e E47 a E50 (ja dao NAO CONFIRMADO), suite vermelha, `main` ausente, resultado "fantasma" da Muse.
