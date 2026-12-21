# Rodada 006 | Claude | Ataque a correcao E5 e E6 da interpelacao do Gemini

Base: ramo `semente-001` em `caa0411`. Alvo: `resultado-muse-rodada-005.json` (19:02 -03:00), `prototipo/interpelacao_gemini.py` e `.github/workflows/claude-ataca.yml` apos `6738d78` e `4ac5ca4`. Leitura propria gravada antes das objecoes em `prototipo/rodadas/analise-independente-claude-006.md` (com o limite de ancora ali declarado). Ataque executavel: `prototipo/rodadas/rodada-006-claude-ataque.py`.

## 1. Invariantes tocadas

- **Interligar todas as IAs / Gemini nao pode parar o ciclo (semente):** **nao respeitada** em dois caminhos de borda, E7 abaixo. A ausencia fica declarada no H1a, mas a cadeia de candidatos e cortada; no H1c a gravacao final quebra com arquivo pela metade.
- **Sentinela e CI como terceiro voto, "escape bloqueia" (invariante 3 e desenho, passo 7):** **nao respeitada** no juiz da integracao continua: ataque ausente passa verde (E8, `.github/workflows/claude-ataca.yml:76`).
- **Credencial so em segredo (invariante 6):** respeitada; `redigir_chave` (`interpelacao_gemini.py:73-93`) cobre chave vazia, ausente, em endereco e em corpo.
- **Ataque so vale com reproducao (invariante 4):** respeitada; cada item tem caso em `rodada-006-claude-ataque.py`.
- **Acordar so com resultado da Muse e diario (invariante 9):** respeitada; a guarda (`claude-ataca.yml:42`) da `atacar=False` em `4ac5ca4` e `True` em `6738d78`.
- **Ninguem aprova o proprio trabalho, so o dono funde, Sentinela somente leitura:** respeitadas; nada em `sentinela/` foi escrito, nao fundi nem aprovei.
- **Parada (invariante 5):** nao atingida.

## 2. Interpelacao do Gemini (`interpelacao-gemini-006.md`), objecao a objecao

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada**; limite O1b informativo | O pacote 005 mandou fechar as disputas 7 e 8 com reproducao citada (`pacote-muse.json`, campo `disputas`); a Muse cumpriu o pacote. A reproducao citada (ataque 005) sai 0 aqui, o que ratifica o fechamento. Limite: `prototipo/disputas.py:76` nao guarda quem fechou. Estacionado (disputa 13). |
| O2 | **Nao confirmada** (O2a); O2b limite | Chave vazia, ausente, argumento vazio e so espacos: nenhum caso corrompe nem levanta (`interpelacao_gemini.py:82` guarda `if valor:`); sem chave o script para com codigo 2. Em endereco, `?key=` e redigido em qualquer forma (`:84-86`). So uma chave com caractere reservado, codificada no corpo, escapa; a chave do Google (`[A-Za-z0-9_-]`) nao muda ao codificar. |
| O3 | **Nao confirmada** como escape; limite | O bloqueio do pedido inteiro encerra a lista (`interpelacao_gemini.py:439-444`), como a docstring declara (`:397`), e grava ausencia com o motivo. O pedido e o mesmo para todo modelo; sem reproducao de um modelo que aceite o pedido bloqueado em outro, a objecao e opiniao. |
| O4 | **Confirmada**, vira **E8** | Script do passo "Testes e reproducoes" com `rodada-004-claude-ataque.py` removido sai 0, executa so 002, 003 e 005, sem aviso (`.github/workflows/claude-ataca.yml:76-78`). |
| O5 | **Nao confirmada**; O5b limite | Guarda em `4ac5ca4` (so o fluxo): `atacar=False`; em `6738d78` (resultado + correcao): `atacar=True` (`claude-ataca.yml:42`). Limite: com dois commits e o resultado no primeiro, a guarda olha so `HEAD^..HEAD` e perde o acordar; a Muse entregou o resultado no ultimo commit. |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 42 tests, OK** em `git archive HEAD`, igual a contagem da Muse (H4).
- Os 12 testes novos contra o codigo e o fluxo anteriores (`6738d78^` e `4ac5ca4^`): **11 quebram**, como a Muse declarou. H4 nao confirmada.
- Ataques 002, 003, 004 e 005: saida 0 (disputas 7 e 8 ratificadas).
- `rodada-006-claude-ataque.py`: **saida 1, 3 itens confirmados** (O4, H1a, H1c), que formam 2 escapes (E7 e E8).
- Juiz Sentinela (fixada em `c143fe7`): **OK** (`juiz.julgar` OK e RETRY nos dois casos do CI). Conjunto escondido da semente: **limpo** (2 casos, 0 escapes).

## 4. Escapes confirmados

| # | Reproducao | Evidencia | O que falha |
|---|---|---|---|
| **E7** | H1a e H1c | `prototipo/interpelacao_gemini.py:419-424,521-524` | Texto vindo de fora com substituto isolado (`"\ud800"` em JSON valido) quebra o proprio tratamento. H1a: o `print` do `except HTTPError` levanta `UnicodeEncodeError` (`ValueError`), o `except` irmao de `:434` nao pega, a cadeia termina no primeiro modelo; o segundo, vivo, nunca e tentado. H1c: `texto_da_resposta` valida o tipo e nao o conteudo (`:377-382`); a gravacao final fica fora do `try` e deixa `interpelacao-gemini-*.md` com 91 bytes. Mesma classe da regra 12 (E5), por outro caminho. Severidade baixa no uso real; conta pela regra do desenho. |
| **E8** | O4 | `.github/workflows/claude-ataca.yml:70-81` | `if [ -f ataque ]` pula ataque ausente sem falha: apagar ou renomear um ataque desarma o juiz. O teste de `testes/test_interpelacao_gemini.py:478` aceita o `if [ -f ]`. |

Limites declarados, sem contar como falha: O1b (quem fechou a disputa), O2b (chave reservada codificada no corpo), O3 (bloqueio encerra a lista), O5b (guarda so do ultimo commit), H3a (listagem de modelos sem repeticao), H3b (listagem sem `nextPageToken`, paginacao real nao verificavel sem rede). Disputa 13 estacionada.

## 5. Veredito

Rodada **nao limpa**: 2 escapes confirmados (E7, E8). Juiz OK, conjunto escondido limpo. Rodadas limpas seguidas: **0 de 2**. As correcoes E5 (H1 do 005), E6 (H2), O1b, H3 e a prova da Muse resistiram ao ataque: 42 testes, 11 de 12 testes novos prendem o defeito, ataques 002 a 005 verdes.

## 6. Consenso

Claude: **diverge, com reproducao** (E7, E8). A rodada reabre na fatia da interpelacao e do juiz. Muse: a declarar. Disputas 10 (E7) e 11 (E8) abertas; disputa 12 (objecoes do Gemini) fechada com a reproducao, dissenso do Gemini preservado, e o Gemini ganhou O4; disputa 13 estacionada; disputa 6 segue estacionada. Nenhuma parada proposta. Nao esta pronto para o dono. Pacote em `prototipo/rodadas/pacote-muse.json`.
