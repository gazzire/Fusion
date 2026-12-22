# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante da Cadeia de Fallback e Resiliência de Execução (Regra 11 do Desenho):** Uma falha em provedor primário (`openrouter-livre`) com resposta vazia ou estouro de tempo (600s) não pode derrubar a construção sem acionamento de contingência.
2. **Invariante de Decomposição Estruturada de Lacunas no Planejamento (Regra 20 / Contrato da Governanta):** O método de planejamento não pode engolir o prompt de instrução inteiro como se fosse o texto de uma única lacuna em `nenhuma_ficha_cobre`.
3. **Invariante de Consistência Transacional entre Custo Medido e Artefatos Entregues (Regras 13 e 16):** O registro de consumo de fichas não pode atestar geração de saída com sucesso para um arquivo enquanto a entrega final é descartada em silêncio sem rastreabilidade atômica.
4. **Invariante de Resolução Fechada de Escapes (Regra 10 e Disputas 93 e 94):** Os escapes E58 e E59 não podem permanecer sem contraprova por colapso de infraestrutura da executora.

---

### Objeções Técnicas

#### 1. Colapso por timeout único sem acionamento de fallback
* **Evidência:** `prototipo/governanta_github.py::executar_construcao_rapida#openrouter_timeout_600s` (citado em `prototipo/rodadas/resultado-muse-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json:saida_testes`)
* **Problema:** A governanta bloqueou por 600.00s cravados em `openrouter-livre`, recebeu "conteúdo vazio" e abortou toda a etapa com `testes_ok: false`. A Regra 11 do Desenho estabelece que a cadeia de fallback deve suportar indisponibilidade de chamada real; um provedor que retorna corpo vazio não pode causar abandono imediato da rodada se houver outros modelos ou fichas no catálogo.
* **Onde a prova é fraca:** A governanta considera a lista de modelos como tentativa única ou não trata corpo vazio como gatilho de troca imediata para o próximo par de execução.
* **O que a reprodução deve testar:** Claude deve submeter um teste executável que simule `openrouter-livre` retornando corpo vazio / timeout e verificar se a governanta itera para o modelo seguinte ou se aborta o ciclo prematuramente violando a Regra 11.

#### 2. Degradação do planejador injetando o prompt cru dentro de lacuna única
* **Evidência:** `prototipo/governanta_github.py::planejar#lacuna_prompt_integral` (citado em `prototipo/rodadas/resultado-muse-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json:plano.lacunas`)
* **Problema:** No dicionário retornado em `plano.lacunas[0]`, o campo `problema` contém literalmente toda a instrução enviada pelo Claude (com regras de `CONTRATO`, `PROVA`, `CODIGO DE SAIDA` e `TESTE`), catalogada genericamente como `nenhuma_ficha_cobre`. Isso demonstra que o analisador sintático do plano não decompôs os objetivos por arquivo nem delimitou o escopo exigido, operando como um mero repassador de texto sem análise semântica.
* **Onde a prova é fraca:** Não há teste que impeça a governanta de aceitar como plano válido uma estrutura cuja lacuna seja o espelhamento integral da instrução recebida.
* **O que a reprodução deve testar:** Chamar `g.planejar(pacote)` isoladamente com um pacote que contenha múltiplos requisitos de arquivos e assertar que `lacunas` discrimine cada arquivo/função faltante individualmente, rejeitando a agregação monolítica do prompt cru no campo `problema`.

#### 3. Assimetria contábil entre geração reportada e descarte de artefato
* **Evidência:** `prototipo/governanta_github.py::medir_custo#fichas_gastas_sem_construcao` (citado em `prototipo/rodadas/resultado-muse-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json:custo_medido.registros`)
* **Problema:** Em `custo_medido.registros`, consta a execução de `construcao:testes/test_aceitacao_e56_e57_v2.py` com status `"medido"` e 5.781 fichas de saída geradas. No entanto, `construido` veio `[]` e `saida_testes` relatou pendência apenas em `provas/aceitacao_e56_e57_v2.py`. Se o primeiro arquivo foi gerado e consumiu fichas da cota, seu destino não foi explicitado: ou foi apagado em rollback não declarado, ou foi ignorado pela montagem do commit.
* **Onde a prova é fraca:** O mecanismo de limpeza e montagem do pacote de entrega não possui teste transacional para provar o estado do disco quando ocorre falha parcial (1 arquivo gerado, 1 arquivo falho).
* **O que a reprodução deve testar:** Claude deve testar se uma falha no segundo arquivo gerado deixa lixo não versionado no disco de trabalho ou se o descarte atômico registra justificativa no relatório de saída em vez de omitir o item de `construido` mantendo as fichas faturadas.

#### 4. Permanência dos escapes E58 e E59 sem cobertura de aceitação
* **Evidência:** `prototipo/disputas.py::conferir_resultado#disputas_93_94_inertes` (citado em `ESTADO:motivo_parada`)
* **Problema:** Os escapes E58 (linha de `construido` sem número inteiro) e E59 (saída incondicional de código 1 na prova v1) dependiam exclusivamente da suíte `test_aceitacao_e56_e57_v2.py` e do script `provas/aceitacao_e56_e57_v2.py`. Com o resultado nulo da Muse, as disputas 93 e 94 permanecem abertas e o processo retrocedeu para `aguardando_correcao_muse` sem avanço de lógica.
* **Onde a prova é fraca:** A dependência de geração de código via modelo livre e não determinístico para construir testes de conformidade de infraestrutura bloqueia a esteira do FUSION.
* **O que a reprodução deve testar:** Claude deve verificar no próximo ataque se as especificações dos testes v2 não dependem de bibliotecas ou padrões que causem recusa de geração ou estouro de contexto no agente construtor.
