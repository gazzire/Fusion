# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Interpelação da Construção da Muse (Rodada 023)

A construção mais recente da Muse falhou criticamente: entrega nula (`construido: []`), `testes_ok: false`, explosão de 39 quebras na suíte (`Ran 776 tests ... FAILED (failures=11, errors=28)`) e inclusão de alucinação no plano aprovado.

---

### Objeções Concretas

#### 1. Entrega nula com consumo de orçamento e suíte em colapso
* **Evidência:** `prototipo/rodadas/resultado-muse-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json::construido#[]` e `prototipo/rodadas/resultado-muse-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json::saida_testes#FAILED_(failures=11,_errors=28)`
* **Invariantes tocadas:** Regra 4 (Muse constrói e prova com testes verdes), Regra 9 (item construído cita linha do diff) e Regra 19.
* **Onde a prova é fraca:** A Muse executou reparo rápido (`construcao_rapida-reparo`), gastou 83.260 fichas ($0,0469 USD) e abortou sem registrar nenhum arquivo em `construido`, deixando 39 falhas e erros em 776 testes. Não há artefato verificável produzido, e o estado do repositório foi deixado quebrado ou poluído por resíduos em disco.
* **O que a reprodução do Claude deve testar:** Reproduzir em ambiente limpo (`git status --ignored` e `python3 -m unittest discover testes/`) se a suíte quebrou por sujeira deixada pela Muse no sistema de arquivos durante a tentativa de escrita de `provas/aceitacao_e51_e52.py` ou se houve regressão estrutural prévia.

#### 2. Alucinação de teste de aceitação no plano da Governanta (`test_aceitacao_E53`)
* **Evidência:** `prototipo/rodadas/resultado-muse-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json::plano.testes_aceitacao#["test_aceitacao_E51","test_aceitacao_E52","test_aceitacao_E53"]` frente a `prototipo/rodadas/resultado-muse-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json::plano.lacunas[0].problema#CONTRATO`
* **Invariantes tocadas:** Regra 1 (semente e escopo fechados) e Regra 18 (validação estrita de tipo e forma de decisões).
* **Onde a prova é fraca:** O contrato fornecido na lacuna determinou taxativamente: *"O arquivo de testes (unittest) define test_aceitacao_E51 e test_aceitacao_E52"*. A Governanta/Muse aprovou um plano contendo `test_aceitacao_E53`, violando a fronteira fechada do pacote (`rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos`).
* **O que a reprodução do Claude deve testar:** Chamar `g.planejar(pacote)` isoladamente com o pacote 023 e validar se o motor de planejamento aceita plano que gere tarefas ou testes fora da lista estrita da lacuna/tarefa.

#### 3. Regressão e inversão de precedência em `test_item_fora_do_escopo_reprova_o_fechamento`
* **Evidência:** `testes/test_aceitacao_viva.py:152::test_item_fora_do_escopo_reprova_o_fechamento#AssertionError:_Tuples_differ:_('sem_prova',_False)_!=_('reprovado',_False)`
* **Invariantes tocadas:** Regras 12, 17 e 18 (validação de estado, portas e caminhos determinísticos de fechamento).
* **Onde a prova é fraca:** O teste exige que um item fora do escopo leve ao estado `reprovado`. O motor retornou `sem_prova`. Isso evidencia que o fluxo de fechamento está checando a existência de provas antes de validar o escopo, mascarando a violação de fronteira que deveria reprovar de imediato.
* **O que a reprodução do Claude deve testar:** Execução pontual via `python3 -m unittest testes.test_aceitacao_viva.TestAceitacaoViva.test_item_fora_do_escopo_reprova_o_fechamento` para comprovar a inversão da ordem de guarda (verificação de prova vs. verificação de escopo).

#### 4. Falha ponta a ponta não diagnosticada em `test_1_aplicativo_reunioes_ponta_a_ponta`
* **Evidência:** `testes/test_primeira_ideia_e_guia.py:19::test_1_aplicativo_reunioes_ponta_a_ponta#AssertionError:_False_is_not_true`
* **Invariantes tocadas:** Regra 10 (reprodução ponta a ponta) e critério de pronto da semente.
* **Onde a prova é fraca:** O teste nuclear de ponta a ponta da primeira ideia colapsou (`rel["entregue"]` veio `False`). Não há diagnóstico no resultado da Muse sobre o motivo da recusa na entrega do relatório.
* **O que a reprodução do Claude deve testar:** Executar `python3 -m unittest testes/test_primeira_ideia_e_guia.py` inspecionando o dicionário `rel` retornado, para isolar se a não-entrega decorre da governanta recusar o plano ou do mock de execução falhar na ausência de rede/token.
