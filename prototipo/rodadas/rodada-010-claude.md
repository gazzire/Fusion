# Rodada 010 | Claude | Reapreciacao: interpelacao 010 do Gemini sobre a construcao da rodada 008

Base: ramo `semente-001` em `ba9827b`. Alvo: o mesmo `resultado-muse-rodada-008.json` atacado na rodada 009. Leitura propria em `prototipo/rodadas/analise-independente-claude-010.md` (limite de ancora declarado ali). Ataque: `prototipo/rodadas/rodada-010-claude-ataque.py`.

**Natureza:** reapreciacao, nao rodada nova. `git diff 687ee1c..HEAD` traz so `interpelacao-gemini-010.md`; nao existe `resultado-muse-rodada-009.json` nem tomada do pacote pela Muse. Pela regra 19 do Desenho, nao soma nem zera rodada limpa.

## 1. Invariantes tocadas

- **Diario impede chamar o mesmo lado duas vezes (invariante 9):** nao respeitada hoje na janela entre `prototipo/adaptadores/muse_estado.py:68` e `prototipo/diario.py:143` (E14, ja no pacote).
- **Parada so com consenso e 2 rodadas limpas (invariante 5):** nao respeitada no campo `melhorias` (`prototipo/motor.py:249`, E15) e no voto `de_pe` (`prototipo/motor.py:298`, E16).
- **Ataque so vale com reproducao (invariante 4):** respeitada; cada item tem caso em `rodada-010-claude-ataque.py`.
- **Acordar so com resultado da Muse (invariante 9):** respeitada; a guarda `.github/workflows/claude-ataca.yml:42` nao acorda com registro so do fluxo.
- **Sentinela e CI como terceiro voto (invariante 3), credencial em segredo (6), assinatura do dono (7), fusao so do dono (8):** respeitadas; nada em `sentinela/` foi escrito, nao fundi nem aprovei.

## 2. Interpelacao do Gemini (`interpelacao-gemini-010.md`), objecao a objecao

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Confirmada** (= E14, G1) | Falha de gravacao do diario depois de `_pedir`: arquivo apagado em `prototipo/adaptadores/muse_estado.py:68`, diario sem a entrega, a Muse e pedida de novo. Ja no pacote (disputa 24). A "prova fraca" que o Gemini aponta em `testes/test_forma_consenso_008.py:182` procede: o teste cobre so arquivo malformado. |
| O2 | **Confirmada** (= E15, S1) | `melhorias` texto vira uma correcao por letra; numero levanta `TypeError` cru (`prototipo/motor.py:249`). Ja no pacote (disputa 25). |
| O3 | **Confirmada** (= E16, S2) | `de_pe: False` sem melhorias chega a `pronto_para_o_dono=True` (`prototipo/motor.py:298`). Ja no pacote (disputa 26). Ressalva: o Gemini descreve o caso com `concorda: True`; o caso e o mesmo (o portao nunca le `de_pe`). |
| O4 | **Nao confirmada** | A guarda `.github/workflows/claude-ataca.yml:42` e o filtro de caminho `.github/workflows/orquestrador.yml:13` so acordam com `resultado-muse-*.json` no registro; reproduzido: registro so com o fluxo atacar=False, com resultado atacar=True. Os dois registros foram limite de processo declarado pela Muse (403), sem disparo fora de hora. Dissenso do Gemini preservado. |
| O5 | **Nao confirmada** | O ataque 008 atual sai 0 (Q1 a Q4 NAO CONFIRMADO); o unico vermelho do 008 original era o Q8, erro de calibragem meu (G2 da rodada 009, NAO CONFIRMADO como mascaramento). As disputas 17 a 20 citam a reproducao e o dissenso (`prototipo/rodadas/disputas.json`). |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 67 tests, OK**.
- `rodada-009-claude-ataque.py`: saida 1 (G1, S1, S2 confirmados; igual a hoje cedo). `rodada-008-claude-ataque.py`: saida 0.
- `rodada-010-claude-ataque.py`: saida 1 (O1 a O3 confirmados por reexecucao); O4, O5 e H6 NAO CONFIRMADO.
- Juiz Sentinela (versao fixada, `sentinela/`): **OK** (inalterado; codigo sem diff). Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 4. Escapes

Nenhum escape novo. Os tres confirmados sao os de sempre: **E14, E15, E16**, sem correcao ainda. Achado novo, no meu pacote e nao no codigo: o `de_pe` falso com melhorias podia ser lido de dois jeitos depois da correcao (a revisao nao e refeita, `prototipo/motor.py:247`). Pacote esclarecido: `de_pe` diferente de True bloqueia sempre.

## 5. Veredito

Construcao inalterada, **nao limpa**. Rodadas limpas seguidas: **0 de 2**. Contador de rodadas segue em 9; esta reapreciacao nao conta. O pacote `rodada-009-corrigir-e14-a-e16` segue pendente (com esclarecimento na instrucao 2 e ataque 010 na instrucao 8). Nenhuma parada proposta. Nao esta pronto para o dono.

## 6. Consenso

Claude: **diverge, com reproducao** (E14 a E16). Muse: a declarar, aguardando tomar o pacote. Disputas 24 a 26 abertas; 28 (objecoes do Gemini 010) fechada com a reproducao citada e dissenso do Gemini sobre O4 e O5 preservado; 27, 22, 16, 13 e 6 estacionadas.
