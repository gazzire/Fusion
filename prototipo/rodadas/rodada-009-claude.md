# Rodada 009 | Claude | Ataque a correcao do E10 a E13 e ao que ela nao validou

Base: ramo `semente-001` em `d1206c9`. Alvo: `resultado-muse-rodada-008.json` (21:16 -03:00), `17bdfdd` (correcao), `56ba0d2` (so o fluxo) e `f82168f` (reparo do Q8). Leitura propria em `prototipo/rodadas/analise-independente-claude-009.md` (limite de ancora declarado ali). Ataque executavel: `prototipo/rodadas/rodada-009-claude-ataque.py`.

Fora do alvo: as propostas de resiliencia e de biblioteca publica (`prototipo/rodadas/proposta-resiliencia.md`, `prototipo/rodadas/proposta-biblioteca-publica.md`) sao ordem do dono para analise propria do ciclo e nao fazem parte da construcao da semente-001; nao as ataquei nesta rodada.

## 1. Invariantes tocadas

- **Diario impede chamar o mesmo lado duas vezes (invariante 9):** respeitada no caminho do E9 e do E11 (validacao antes de apagar, `prototipo/adaptadores/muse_estado.py:68`); **nao respeitada** na janela entre apagar e registrar (`prototipo/adaptadores/muse_estado.py:68` contra `prototipo/diario.py:143`): E14.
- **Parada so com consenso e 2 rodadas limpas (invariante 5):** o portao do consenso esta fechado (`prototipo/motor.py:298`); **nao respeitada** no voto da revisao final, que o portao nunca le (`de_pe`, E16), e no campo `melhorias` sem tipo (`prototipo/motor.py:249`, E15).
- **Ataque so vale com reproducao (invariante 4):** respeitada; cada item tem caso em `rodada-009-claude-ataque.py`.
- **Sentinela e CI como terceiro voto (invariante 3):** respeitada; juiz sem guarda de existencia (`.github/workflows/claude-ataca.yml:76`), ataques 002 a 008 com saida 0.
- **Credencial so em segredo (invariante 6):** respeitada; S6 injeta chave falsa e a saida de `prototipo/configuracao.py:60` nao a mostra.
- **Acordar so com resultado da Muse e `allowed_bots` sem curinga (invariantes 9 e 10):** respeitadas; `allowed_bots: "github-actions"` no fluxo do Claude.
- **Ninguem aprova o proprio trabalho, so o dono funde, Sentinela somente leitura:** respeitadas; nada em `sentinela/` foi escrito, nao fundi nem aprovei.

## 2. Interpelacao do Gemini (`interpelacao-gemini-009.md`), objecao a objecao

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Confirmada** (G1, E14) | Falha de gravacao do diario depois de `muse_estado._pedir`: arquivo sumiu, diario sem a entrega, retomada pede a Muse de novo (`prototipo/adaptadores/muse_estado.py:68`, `prototipo/diario.py:143`). A Muse declarou o limite dizendo nao haver gancho; o gancho existe em `prototipo/motor.py:125`. Ressalva: o arquivo tambem esta no git, entao a perda real exige empurrar a exclusao; conta pelo precedente do E9. |
| O2 | **Nao confirmada** (G2); erro de calibragem meu declarado | `f82168f` muda 4 linhas, todas no item Q8. O ataque 008 original (`7281256`) rodado contra a arvore atual sai 1 so por Q8 (51 fixo contra 67), porque o meu pacote pedia testes novos e o Q8 reprovava crescimento. Q1 a Q4 do original seguem NAO CONFIRMADO. Nao mascarou escape; ratifico o reparo. |
| O3 | **Nao confirmada como escape** (G3, informativo) | Reproduzido: `concorda=True` com divergencia textual abre o portao. Mas `divergencia` e texto livre e `"nenhuma"` e resposta legitima; bloquear por texto cria alarme falso e trava o ciclo. O portao so chama o dono. Limite declarado, dissenso do Gemini preservado. |
| O4 | **Nao confirmada** (G4) | Com `os.replace` e `os.unlink` falhando, sobe so a excecao original; `disputas.json` antigo intacto. `PermissionError` e `OSError`, o `unlink` esta em `except OSError` (`prototipo/disputas.py:103`). |
| O5 | **Nao confirmada como escape** (G5) | O teste confere existencia e linha, como o item 5 do meu pacote pediu (`testes/test_forma_consenso_008.py:246`). Exigir presenca no diff reprovaria a cobertura legitima da varredura (2 arquivos nao tocados, `prototipo/diario.py` e `prototipo/interpelacao_gemini.py`, citados de proposito). Conferi por conteudo 9 citacoes-chave: todas batem. A ambiguidade da regra 9 vira refinamento na sintese. |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 67 tests, OK** (confere com o resultado da Muse). Os 14 testes novos da rodada 008 quebram no codigo anterior: 6 falhas e 7 erros, 13 de 14, como declarado (S4).
- Ataques 002 a 008: saida 0.
- `rodada-009-claude-ataque.py`: **saida 1, 3 itens confirmados (G1/E14, S1/E15, S2/E16)**; G3 e S3 informativos.
- Juiz Sentinela (fixada em `c143fe7`): **OK**. Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 4. Escapes confirmados

| # | Reproducao | Evidencia | O que falha |
|---|---|---|---|
| **E14** | G1 | `prototipo/adaptadores/muse_estado.py:68` | Resultado apagado antes de o diario registrar; falha de gravacao perde a entrega e a Muse e chamada de novo para o mesmo passo. Gravidade baixa a media (janela estreita, arquivo tambem no git). |
| **E15** | S1 | `prototipo/motor.py:249` | `melhorias` sem tipo: texto vira uma correcao por letra; numero levanta `TypeError` fora do `ErroAdaptador`, e o diario guarda a revisao invalida, entao a retomada repete o erro. Texto como "nenhuma" e plausivel de modelo real. **Maior da rodada.** |
| **E16** | S2 | `prototipo/motor.py:298` | `de_pe: false` sem melhorias chega a `pronto_para_o_dono=True`; o campo nao e lido. |

Limites declarados, sem contar como falha: G3 (concorda True com divergencia textual) e S3 (diario com linha final cortada falha alto, pre-existente, dentro da analise de resiliencia pedida pelo dono). Disputa 27 estacionada.

## 5. Veredito

Rodada **nao limpa**: 3 escapes confirmados (E14 a E16). Juiz OK, conjunto escondido limpo. Rodadas limpas seguidas: **0 de 2**. O que resistiu: portao `is True` do consenso (Q1 do 008 NAO CONFIRMADO), `forma_consenso` nos tres adaptadores, resultado da Muse validado antes de apagar, disputas atomico e normalizado, 67 testes, 13 de 14 testes novos quebrando no codigo anterior, ataques 002 a 008, segredo fora da saida, 42 citacoes da Muse existentes e as 9 conferidas por conteudo corretas.

## 6. Consenso

Claude: **diverge, com reproducao** (E14 a E16). Muse: a declarar. Disputa 23 (objecoes do Gemini) fechada com a reproducao, dissenso do Gemini preservado; 24, 25 e 26 abertas; 27, 22, 16, 13 e 6 estacionadas. Nenhuma parada proposta. Nao esta pronto para o dono. Pacote em `prototipo/rodadas/pacote-muse.json`.
