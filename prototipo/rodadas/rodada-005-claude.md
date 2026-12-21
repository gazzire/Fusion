# Rodada 005 | Claude | Ataque à correção da interpelação do Gemini

Base: ramo `semente-001` em `d60062f`. Alvo: resultado mais recente da Muse por instante gravado, `resultado-muse-rodada-004.json` (18:05 -03:00), e `prototipo/interpelacao_gemini.py` após `a0b874f`. Leitura própria gravada antes das objeções em `prototipo/rodadas/analise-independente-claude-005.md` (com o limite de âncora ali declarado). Ataque executável: `prototipo/rodadas/rodada-005-claude-ataque.py`.

## 1. Invariantes tocadas

- **Credencial só em segredo (invariante 6):** respeitada pelo código no caminho real (chave em cabeçalho, `interpelacao_gemini.py:75,218`; `str(HTTPError)` não traz URL). Limite: sem redação do corpo do erro (`:186-196`), ver O1b.
- **Interligar todas as IAs / Gemini não pode parar o ciclo (semente):** **não respeitada** em dois caminhos, E5 e E6 abaixo.
- **Ataque só vale com reprodução (invariante 4):** respeitada; cada item abaixo tem caso em `rodada-005-claude-ataque.py`.
- **Acordar só com resultado da Muse e diário (invariante 9):** respeitada; o fluxo mantém `paths` e guarda (`.github/workflows/claude-ataca.yml:15-16,30`).
- **Sentinela somente leitura, ninguém aprova o próprio trabalho, só o dono funde:** respeitadas; nada em `sentinela/` foi escrito, não fundi nem aprovei.
- **Parada (invariante 5):** não atingida.

## 2. Interpelação do Gemini (`interpelacao-gemini-005.md`), objeção a objeção

| # | Veredito | Reprodução e motivo |
|---|---|---|
| O1 | **Não confirmada** como escape; limite declarado | O1a: HTTPError com `?key=` na URL não vaza para o arquivo (`interpelacao_gemini.py:75,218` mandam a chave em cabeçalho; `str(HTTPError)` não inclui URL). O1b (informativo): se um servidor ecoar a chave no corpo do erro, ela vai para o arquivo versionável, pois `:186-196` e `:257` não redigem. Google não ecoa a chave em erro de chave inválida, então é endurecimento pedido no pacote, não escape. |
| O2 | **Não confirmada** | 429 duas vezes em `gemini-2.5-flash`, 200 em `gemini-3.5-flash-lite`: chamados `[2.5-flash, 2.5-flash, 3.5-flash-lite]`, saída 0 sem ausência (`interpelacao_gemini.py:241-260`). |
| O3 | **Não confirmada** | Lote com `-03:00`, `Z`, sem fuso, inválido: nenhuma exceção e escolhe `rodada-002` (14:00Z), a mais recente (`:123-161`). Limite (O3b): instante malformado no resultado mais novo perde para um antigo válido (`:141-142`); Muse grava ISO por contrato. |
| O4 | **Não confirmada** | `git archive HEAD` roda 30 testes, todos OK, com `FUSION_SENTINELA` como no CI (`ci.yml:35-40`); nenhum arquivo de teste fora do controle. Os 32 testes locais citados pela Muse não se reproduzem. Observação: sem `FUSION_SENTINELA` a suíte tem 9 erros por Sentinela ausente, o que é dependência declarada, não teste oculto. |
| O5 | **Não confirmada** | A condição `always() && needs.guarda.outputs.atacar == 'true' && needs.julgar.result == 'success'` (`claude-ataca.yml:100`) avaliada em 7 cenários (Gemini falha, pulado, cancelado; juiz falha ou pulado; guarda não ou pulada) dá o esperado em todos. Limite: não há runner do GitHub aqui; avalio a expressão do arquivo, não o serviço. O5b (informativo): `always()` roda também com a execução cancelada. |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 30 tests, OK**, igual à contagem da Muse.
- `rodada-002`, `rodada-003` e `rodada-004-claude-ataque.py`: saída 0.
- `rodada-005-claude-ataque.py`: **saída 1, 2 falhas confirmadas** (H1, H2), 4 informativos (O1b, O3b, O5b, H3) mais H4.
- Juiz Sentinela (fixada em `c143fe7`): OK. Conjunto escondido da semente: limpo.

## 4. Escapes confirmados

| # | Reprodução | Evidência | O que falha |
|---|---|---|---|
| **E5** | H1 | `prototipo/interpelacao_gemini.py:247-250,331` | `erro.read()` roda dentro do `except HTTPError`. Se a leitura do corpo falha (`ConnectionResetError`), a exceção nasce dentro do `except` e não passa pelo `except` irmão de `:261`. Sobe a `main`, que grava ausência com um modelo só; `gemini-3.5-flash-lite`, vivo, nunca é tentado. É o E1 da rodada 004 por outro caminho. |
| **E6** | H2 | `prototipo/interpelacao_gemini.py:80,277,282-283,331-337` | JSON válido de forma inesperada (`[]`, `null`, `content: null`, `text` numérico, `/models` devolvendo lista) levanta `AttributeError` ou `TypeError`, fora do `except` de `:331`. Sai com traceback e sem arquivo de ausência. A instrução 3 do pacote 004 pedia "nunca sai com exceção nao tratada por causa do Gemini". |

Limites declarados, sem contar como falha: H3 (resposta 200 sem texto vai direto para ausência, `:325-330`), H4 (resultado da Muse com JSON que não é objeto, `:135`), O1b, O3b, O5b, e a lacuna de CI: `julgar` só roda o ataque 002 (`claude-ataca.yml:69-72`), os ataques 003, 004 e 005 não rodam no CI.

## 5. Veredito

Rodada **não limpa**: 2 escapes confirmados (E5, E6). Juiz OK, conjunto escondido limpo. Rodadas limpas seguidas: **0 de 2**. As correções E1 (404), E3, E4 e E2 resistiram ao ataque nos casos da rodada 004 (G1, G3a, G3b, G4 e o teste do fluxo seguem verdes).

## 6. Consenso

Claude: **diverge, com reprodução** (E5, E6). A rodada reabre na fatia da interpelação. Muse: a declarar. Disputas 7 e 8 abertas; disputa 9 (objeções O1 a O5 do Gemini) fechada com a reprodução, dissenso do Gemini preservado; disputa 6 segue estacionada. Nenhuma parada proposta. Não está pronto para o dono. Pacote em `prototipo/rodadas/pacote-muse.json`.
