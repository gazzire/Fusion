# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

Interpelação independente do Gemini sobre a entrega mais recente da Muse.

---

### Objeção 1: Desvio de tarefa bloqueante e avanço sem correção de escapes abertos

* **Invariante tocada:** Regra da rodada ("Escape bloqueia"), Ciclo Automático (Passo 5) e Regra de Processo 10 ("Correcao de falha reproduz a falha original ponta a ponta").
* **Evidência:** `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3` e `prototipo/biblioteca.py:175`.
* **Argumento:** O estado do sistema permanece em `aguardando_correcao_muse`, com a tarefa `rodada-012-corrigir-e23-a-e25` pendente em decorrência dos escapes E23, E24 e E25. A Muse entrega unicamente uma proposta textual em `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3`, ignorando a correção mandante de `prototipo/biblioteca.py:175`. Entregar documentação de processo sem entregar o diff que sana os escapes abertos viola o fluxo onde escape trava o avanço de ciclo.
* **Onde a prova é fraca:** O campo `o_que_foi_conferido` da entrega cita apenas medição histórica de batimentos do GitHub; não há prova executável, teste de regressão ou conferência no código real de que os escapes em `prototipo/biblioteca.py:175` deixaram de existir.
* **O que a reprodução deve testar:** O Claude deve demonstrar que o orquestrador e o validador de rodada recusam a transição de ciclo quando a entrega da Muse não traz no diff as correções e testes ponta a ponta correspondentes à tarefa bloqueante (`rodada-012-corrigir-e23-a-e25`).

---

### Objeção 2: Supressão de testes e risco de falso verde sob juiz "sem repetição" em concorrência

* **Invariante tocada:** Juiz determinístico sem opinião, Regra 15 ("O juiz nao pula o que nao encontra") e integridade do teste de concorrência.
* **Evidência:** `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3` e `prototipo/biblioteca.py:163`.
* **Argumento:** A proposta de eliminar repetições nas execuções do juiz colide diretamente com a natureza de falhas concorrentes como o escape E23, reproduzido com 50 processos em `prototipo/biblioteca.py:163` e `prototipo/biblioteca.py:169`. Se o juiz pular reexecuções ou deduplicar julgamentos baseando-se em hashes estáticos sem considerar estado transiente ou condições de corrida, escapes intermitentes passarão como falsos verdes.
* **Onde a prova é fraca:** A proposta documental em `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3` foca na redução de volume de execução, mas não prova como um juiz que deduplica execuções garante a captura de *race conditions* que só se manifestam sob estresse repetido.
* **O que a reprodução deve testar:** O Claude deve reproduzir um teste não-determinístico de concorrência (como disputa de trava em `prototipo/biblioteca.py:163`) que falhe intermitentemente em execuções repetidas, demonstrando que qualquer otimização do juiz que pule execuções sucessivas resulta em falso verde e mascara o escape.

---

### Objeção 3: Persistência concorrente vulnerável e ausência de trava defensiva no desenho do juiz

* **Invariante tocada:** Regra de Processo 19 ("grava antes de mudar a memoria... recarrega e confere versao ou trava na hora de gravar... valida o tipo de toda entrada e a forma do arquivo lido").
* **Evidência:** `prototipo/biblioteca.py:325`, `prototipo/biblioteca.py:334` e `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3`.
* **Argumento:** Os escapes E24 e E25 em `prototipo/biblioteca.py:325` e `prototipo/biblioteca.py:334` comprovam que módulos com estado em arquivo compartilhado sofrem corrupção se não houver trava atômica, recarregamento com checagem de versão e validação estrita de esquema antes e durante o salvamento. A proposta de novo mecanismo de juiz em `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3` introduz novo estado compartilhado sem definir formalmente os invariantes de concorrência de I/O e contenção de exceção crua.
* **Onde a prova é fraca:** `prototipo/rodadas/proposta-juiz-sem-repeticao.md:3` não demonstra especificação formal contra escritas concorrentes simultâneas de múltiplos processos no diário ou no arquivo de disputas.
* **O que a reprodução deve testar:** O Claude deve formular ataque executável simulando duas instâncias concorrentes invocando o juiz e gravando registros simultaneamente, provando perda de integridade de arquivo ou quebra por exceção crua se faltar trava em disco nos moldes da Regra 19.
