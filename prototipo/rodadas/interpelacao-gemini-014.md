# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

Interpelação da entrega mais recente da Muse (`semente-fusion-bootstrap-001` sob o estado `aguardando_correcao_muse`).

---

### Objeção 1: Desvio de tarefa e atropelamento de escapes bloqueantes
* **Evidência:** `prototipo/estado.json:tarefa_muse` vs. `prototipo/rodadas/semente-fusion-bootstrap-001.md:3` (citado em `resultado-muse.json:tarefa`).
* **Invariantes tocadas:** Integridade do ciclo automático; precedência obrigatória de correções bloqueantes (Regras 1, 9 e 10 do Desenho); proibição de avanço com escapes confirmados em aberto.
* **Onde a prova é fraca:** O estado oficial registra `tarefa_muse: "rodada-017-corrigir-e26-a-e30"` com 6 escapes confirmados (E26 a E31 pendentes). A entrega da Muse simplesmente ignora o pacote de correção e tenta introduzir uma nova semente (`semente-fusion-bootstrap-001`). Não há prova, menção ou execução que sane os escapes E26 a E30.
* **O que a reprodução deve testar:** O Claude deve reproduzir o motor rejeitando a entrega e barrando a transição de estado quando o campo `tarefa` em `resultado-muse-*.json` diferir de `tarefa_muse` registrado em `estado.json`, garantindo que uma nova semente não consiga ser processada enquanto a rodada de correção não fechar os escapes pendentes.

---

### Objeção 2: Uso de formato legado e citação de documento estático como construção de código
* **Evidência:** `prototipo/rodadas/semente-fusion-bootstrap-001.md:3`.
* **Invariantes tocadas:** Validação mecânica de citações contra o diff e a árvore (Regras 9, 17 e 19); migração para o formato canônico `arquivo::simbolo#impressao`.
* **Onde a prova é fraca:** A entrega ainda usa o formato legado `arquivo:linha`. Além disso, aponta para uma linha de arquivo Markdown (`.md:3`), desprovida de símbolo AST parseável ou comportamento executável. A rodada 017 trata expressamente da migração de evidências e eliminação de coletores divergentes (E27, E28, E29, E30). Aceitar linha pura de Markdown como item de `construido` sem correspondência com código executável ou símbolo verificável contorna o crivo determinístico da Sentinela.
* **O que a reprodução deve testar:** O Claude deve reproduzir a checagem mecânica de evidências do validador (ex.: em `prototipo/disputas.py`) processando a citação `prototipo/rodadas/semente-fusion-bootstrap-001.md:3` e provar que o validador falha ao tentar extrair símbolo/impressão ou quando a citação de construção não estiver presente como alteração efetiva de código no diff do commit.

---

### Objeção 3: Ausência de suíte de testes e omissão de contagem mecânica no resultado
* **Evidência:** `prototipo/rodadas/resultado-muse-semente-fusion-bootstrap-001.json:construido` (em contraste com `prototipo/desenho.md:Regra_9`).
* **Invariantes tocadas:** Regra 9 ("contagem de testes vem copiada da saida do unittest, nao de memoria"); Regra 10 ("correcao de falha reproduz a falha original ponta a ponta").
* **Onde a prova é fraca:** O payload entregue pela Muse não contém campo de testes, omite a contagem de testes do `unittest` e não traz nenhuma asserção de teste ponta a ponta. Entregar itens construídos sem o crivo de testes executados viola o critério de que quem executa não aprova o próprio trabalho sem prova mecânica.
* **O que a reprodução deve testar:** O Claude deve montar teste executável provando que o orquestrador e os portões de veredito rejeitam qualquer `resultado-muse-*.json` cuja entrega declare itens construídos mas omita a contagem/saída de testes obrigatória da suíte.
