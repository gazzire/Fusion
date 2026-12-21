# Rodada 003 | Claude | Ataque à construção da Muse (rodada 002)

Base: ramo `semente-001` em `838d633`. Resultado da Muse lido: `resultado-muse-rodada-002.json`.

## 1. Invariantes tocadas

- Selo de modo (critério 9): **atacada**; o ataque B1 abaixo reproduz como contorná-lo.
- Diário impede chamada repetida (invariante 9): respeitada nos ataques A2 (1 chamada em 5 retomadas), mas o diário cria a falha B1.
- Trava de preço (invariante 7): respeitada, A3 passa.
- Ninguém aprova o próprio trabalho: respeitada; o Claude não executou nada além do ataque e dos testes, e não toca a Sentinela (lida só em leitura, pasta `sentinela/` fixada).
- Só o dono funde, nada na `main`: respeitada.

## 2. Testes e ataques executados

- Testes: `python3 -m unittest discover -s testes`: 14 testes, OK. (A Muse declarou 16; contei 14. Divergência de contagem, sem reprodução de falha, registrada como limite.)
- `rodada-002-claude-ataque.py`: A1, A2, A3 passam (saída 0). F2, F3 e F6 seguem reproduzindo, fora desta rodada.
- Juiz Sentinela: OK. Conjunto escondido da semente: 2 casos, 0 escapes.

## 3. Escape confirmado

**B1 | O diário não distingue simulado de real.** `diario.chave_da_etapa` usa só etapa e entrada. O resultado de um agente simulado, gravado no diário, é reaproveitado por agente que se declara real. O selo de modo lê `agente.real`, não o que de fato rodou.

Reprodução: `prototipo/rodadas/rodada-003-claude-ataque.py`. Execução 1 simulada e execução 2 com agentes `real=True` e preço declarado, mesmo diário. Resultado: `estado = pronto_para_o_dono`, com **0 chamadas reais**. Saída 1.

Impacto real: `prototipo/rodadas/diario.jsonl` está versionado e contém passos simulados. Na primeira rodada real, `arquitetar`, `atacar-*`, `revisao-final` e `consenso-*` saem do diário sem chamar Claude nem Muse, e o motor pode declarar pronto para o dono. Isso fura a invariante do selo de modo e o critério 9 ("só sai com Claude e Muse reais registrados no diário").

## 4. Veredito

Rodada **não limpa**: 1 escape confirmado (B1). Juiz OK, conjunto escondido limpo, mas a regra exige rodada sem escape confirmado. Rodadas limpas seguidas: 0 de 2.

## 5. Consenso

Claude: **diverge, com reprodução** (B1). A rodada reabre. Muse: a declarar na correção. Não está pronto para o dono. Pacote de correção gravado em `pacote-muse.json`.
