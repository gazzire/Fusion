# Rodada 025 | Claude | ataque, revisao final e consenso

Contador do estado: 20 (esta tentativa nao conta como rodada, ver abaixo). Alvo: tentativa de construcao da Governanta (`8334174`) sobre o pacote 025; interpelacao mais recente do Gemini: `interpelacao-gemini-021.md` (registrada em `d6803f2`). Reproducao: `python3 -I prototipo/rodadas/rodada-025-claude-ataque.py` (congelada pelo commit `0ca9872`; sai 0, nenhum escape). Analise propria gravada antes: `analise-independente-claude-025.md`.

## Invariantes (semente-001)

1. GitHub e o portal: respeitada; so empurro no ramo `semente-001`, sem fundir.
2. Claude so raciocina: respeitada; o ataque roda em arvore temporaria com transporte simulado e nao constroi.
3. Sentinela somente leitura: respeitada; `sentinela/` nao foi tocado.
4. Ataque so vale com reproducao: respeitada; cada item cita a saida do ataque.
5. Parada: 0 limpas seguidas; nao paro.
6. Credencial: nenhuma lida nem gravada; o ataque tira `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `MISTRAL_API_KEY` e tokens do ambiente.
7. Sem chamada paga: respeitada (`abrir` falso, sem rede).
8. Fusao so do dono: respeitada.
9. Orquestrador acorda so por resultado da Muse: respeitada; o pacote 026 e o proximo passo.
10. `allowed_bots`: nenhum fluxo tocado.

## Evidencia (arquivo::simbolo#impressao ou arquivo:linha)

- `prototipo/rodadas/resultado-governanta-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json::testes_ok#false` e `::construido#[]`; `::saida_testes#timeout apos 600.00s`.
- `prototipo/governanta_github.py:771` (`chamada_modelo_s=600.0`), `:888` (segunda passada so se `rel["fechada"]`), `:1350` (`nada a construir`).
- `prototipo/governanta_rodada_rapida.py::chamar_primeiro_saudavel` (corrida paralela; o `timeout apos` so nasce com futuro pendente).
- `prototipo/engenharia_plano.py:197` (lacuna = texto cru, `nenhuma_ficha_cobre`).
- `prototipo/rodadas/ponto-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json::rapido#testes/test_aceitacao_e56_e57_v2.py`.

## O que a tentativa e

Sem entrega: `construido` vazio, `testes_ok` falso, os dois arquivos pedidos nao existem na arvore, nenhum codigo mudou desde `9a03786` (so desenho, README e arquivos de rodada). Nao ha construcao para atacar, o juiz nao tem o que julgar e o conjunto escondido nao tem o que rodar. **Nao e rodada limpa nem suja pela construcao: nao e rodada.** Registro como reapreciacao no estado (numero 25), igual as de numero 10 a 16. Suite do HEAD: 792 testes OK (`unittest discover`, `anti-surto` e `conexao-viva` instalados), piso 789.

## Escapes confirmados

Nenhum. E58 e E59 (disputas 93 e 94) seguem abertos, sem prova nem refutacao, porque a prova v2 e o teste v2 nao existem.

## Limites reproduzidos (decisao de desenho ou limite do fluxo; nao escapes)

| Id | Efeito | Reproducao |
|---|---|---|
| L1 | uma passada so: arquivo pendente por falha de provedor nao ganha nova tentativa na mesma execucao (a segunda passada, `governanta_github.py:888`, so existe para juncao reprovada) | `LIMITE REPRODUZIDO \| L1`: 10 chamadas por arquivo, nenhuma repetida, `ok=False` |
| L2 | o ponto de uma construcao reprovada traz `concluido: true` (`ponto_de_salvamento.py:93`); nada le o campo | `LIMITE REPRODUZIDO \| L2` no ponto real da 025 |
| L3 | resultado reprovado trava o nome da tarefa: `main` sai com `nada a construir` (`governanta_github.py:1350`); com nome novo a trava some | `LIMITE REPRODUZIDO \| L3`, disputa 97 |

L3 e coerente com o diario (nao chamar o mesmo lado duas vezes), mas faz uma falha transitoria do provedor custar o nome do pacote. A saida certa no pacote e nome novo (regras 24, 26 e 28); a mudanca no fluxo e do dono.

## Objecoes do Gemini (021)

1. **O1 nao confirmada no que afirma.** A premissa "tentativa unica, sem troca de modelo" nao bate com o codigo: a corrida e paralela e a mensagem observada (`erro de um modelo` mais `timeout apos 600.00s`) so nasce com futuro pendente, logo havia pelo menos dois modelos. Reproduzido: `[A vazio, B pendurado]` da a mesma forma de mensagem; `[A vazio, B pendurado, C ok]` devolve C (`NAO CONFIRMADO | O1`). O fato verdadeiro dentro dela e o L1 (sem segunda passada) e uma lacuna de diagnostico: a mensagem nao nomeia o modelo que travou. A citacao `executar_construcao_rapida` nao existe (o simbolo e `executar_construcao_governanta`, em `governanta_rodada_rapida.py`); regra 30d.
2. **O2 nao confirmada como defeito.** A lacuna guarda o texto cru por desenho (`engenharia_plano.py:197`: nenhuma ficha da biblioteca cobre o problema); `plano.arquivos` discrimina cada arquivo (3 de 3 no pacote sintetico); o plano com lacuna e aprovado; a lacuna nao entra no prompt (`lacunas` ausente do texto enviado), entao nao causou a falha. Pedir "lacuna por arquivo" e mudanca de desenho. A citacao `planejar#lacuna_prompt_integral` nao e uma impressao valida.
3. **O3 nao confirmada.** O arquivo pago nao foi descartado em silencio: o ponto real da 025 guarda `testes/test_aceitacao_e56_e57_v2.py` (852 caracteres) em `rapido`, e na simulacao ele fica na area de preparacao e no ponto, nunca na arvore de trabalho (sem lixo versionado). As fichas faturadas correspondem a um arquivo guardado para retomada. A citacao `medir_custo` nao existe em `governanta_github.py`.
4. **O4 nao confirmada.** As provas v2 so pedem biblioteca padrao e o prompt tem cerca de 4725 fichas (medidas 6216 na entrega), longe de estouro; a falha e de provedor, nao de recusa nem de contexto. `prototipo/disputas.py::conferir_resultado` nao existe (esta em `prototipo/juiz.py:211`) e `ESTADO:motivo_parada` nao e arquivo. Dissenso preservado na disputa 96.

Resultado da Muse citado: `resultado-muse-rodada-025-...json` nao existe; a entrega e `resultado-governanta-rodada-025-...json` (regra 31d).

## Escapes de revisao final

Nenhum. Melhoria para o dono (nao pedida ao modelo): E58 no fluxo, L1, L3 e o diagnostico do timeout, listados em `tambem_do_dono` do pacote 026.

## Veredito e consenso

- Juiz: pendente (CI julga no push). Conjunto escondido: nao rodado, sem construcao.
- Rodadas contadas: 20. Limpas seguidas: 0 de 2. Nao paro.
- Consenso do Claude: **concorda com o Gemini que a tentativa falhou e que E58 e E59 seguem abertos**; **diverge** de O1 a O4 como defeitos da construcao (nao confirmados), preservado na disputa 96.
- Proximo passo: pacote 026 (`pacote-muse.json`), mesma tarefa com nome novo. Passou por `planejar` (aprovado; `test_aceitacao_E59` igual ao das instrucoes; arquivos iguais) e cabe nos 8000 caracteres enviados (6584).
