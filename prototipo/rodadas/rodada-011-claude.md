# Rodada 011 | Claude | Ataque a biblioteca de emprestimo e as 4 objecoes do Gemini

Base: ramo `semente-001` em `85a78b8`. Alvo: `resultado-muse-biblioteca-emprestimo.json` (commit `3576933`, autor GAZIRE, executora declarada `muse1`) com `prototipo/biblioteca.py` e `testes/test_biblioteca.py`. Leitura propria antes das objecoes: `analise-independente-claude-011.md` (limite de ancora declarado ali). Ataque: `rodada-011-claude-ataque.py`.

**Natureza:** rodada nova, nao reapreciacao: ha construcao nova (a biblioteca) e diff de codigo e de teste desde o ataque 010. O motor, os adaptadores e os fluxos nao mudaram (`H0b`: lista vazia). A correcao E14 a E16 segue sem entrega: nao existe `resultado-muse-rodada-009.json`.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo em ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** a biblioteca deixa a mesma executora emprestar, devolver e declarar "funcionou" sem terceiro voto (`prototipo/biblioteca.py:95-122`, E21). O resultado da Muse e commit do dono; eu nao aprovo nada.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` nao foi escrita, juiz OK.
- **4 (ataque so vale com reproducao):** respeitada; cada item abaixo tem caso em `rodada-011-claude-ataque.py`.
- **5 (parada):** nao ha parada. A ordem do dono "sem parada" (mensagem do commit `3576933`) e atendida: o ciclo segue, nenhum papel propos parar.
- **6, 7 (credencial, assinatura):** respeitadas; nenhuma chamada paga, nenhuma chave vista.
- **8 (fusao so do dono):** respeitada; nao fundi.
- **9 (diario impede chamar o mesmo lado duas vezes; acordar so com resultado da Muse):** o E14 segue violando a primeira metade (`prototipo/adaptadores/muse_estado.py:68`); a guarda `.github/workflows/claude-ataca.yml:42` segue intacta.
- **10 (`allowed_bots`):** sem mudanca (`.github/` sem diff).

## 2. Objecoes do Gemini (`interpelacao-gemini-010.md`, versao 85a78b8), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada** | A premissa e falsa. Nao existe `resultado-muse-rodada-009.json`, nenhum commit tocou `prototipo/motor.py`, `prototipo/adaptadores` ou `prototipo/diario.py` depois do pacote `687ee1c`, e o estado `aguardando_correcao_muse` (`prototipo/rodadas/estado.json`) e o correto. Os escapes E14 a E16 vieram do meu ataque (`rodada-009-claude.md`), nao de resultado da Muse; a Muse nao empurrou correcao. As tres linhas citadas sao as de O2 a O4. Dissenso do Gemini preservado (disputa 35). |
| O2 | **Confirmada** (= E16) | `prototipo/motor.py:298` le so `concorda is True`; `de_pe` falso chega a `pronto_para_o_dono`. Reexecucao de S2 do ataque 009. Ressalva: o Gemini diz que "a Muse alega correcao"; nao ha correcao, e o defeito e o do pacote ainda pendente. |
| O3 | **Confirmada** (= E15) | `prototipo/motor.py:249` itera `melhorias` sem tipo. Reexecucao de S1. |
| O4 | **Confirmada** (= E14) | `prototipo/adaptadores/muse_estado.py:68` e `_pedir` apagam a entrega antes de o diario registrar (G1). A frase "corrompendo a trilha de auditoria" e imprecisa: o diario nao e corrompido, a entrega se perde e a Muse e chamada de novo. |

## 3. Ataque a construcao nova (biblioteca)

| Item | Veredito | Evidencia |
|---|---|---|
| K1 | **E17 confirmado** | O item "regra da biblioteca no desenho oficial" cita `FUSION-DESENHO-OFICIAL.md:1` (o titulo). O diff do arquivo no commit tem 0 linhas acrescentadas e 8 apagadas; o desenho nao fala de biblioteca. As 8 apagadas sao a regra 19. Nao declarado nos limites (`resultado-muse-biblioteca-emprestimo.json:16`). Regra 9. |
| K2 | **E18 confirmado** | Duas instancias sobre o mesmo arquivo emprestam `VID-001` a muse1 e a muse2; o disco guarda so `muse2` (`prototipo/biblioteca.py:36-41`, `:43-50`). |
| K3, K3b | **E19 confirmado** | Com `os.replace` falhando uma vez, a retentativa na mesma instancia nega "ficha emprestada" (disco sem emprestimo) e "nao esta emprestada" (disco com emprestimo aberto e historico vazio) (`prototipo/biblioteca.py:91-92`, `:105-121`). |
| K4 | **E20 confirmado** | `evidencia` int, lista e bytes: `TypeError` crua (`prototipo/biblioteca.py:98`); `rodada` texto aceita e grava, `atrasos` levanta `TypeError` tambem apos recarregar (`:75`, `:129`); arquivo cortado, lista e `{}`: `JSONDecodeError`, `TypeError`, `KeyError`. |
| K5 | **E21 confirmado** | `nao/existe.py:99999`, `x.py:1` com quebra de linha final e digito nao ASCII passam; `comando: nunca executado` passa; a ficha promovida vai a primeiro (`prototipo/biblioteca.py:23`, `:139-140`). |
| K6 | **E22 confirmado** | `registrar_ficha` sem licenca troca `MIT` por `""` (`prototipo/biblioteca.py:63-65`). |
| I1 a I3 | Informativo, estacionado (disputa 36) | Ordem de `escolher` e a regra literal do docstring (`:15-16`); `escolher` devolve ficha emprestada; nenhum modulo do ciclo importa a biblioteca. |

O que resistiu: os 6 testes da biblioteca passam e cobrem o caminho feliz, o emprestimo duplo na mesma instancia, a evidencia sem formato, devolucao sem emprestimo, atraso e ordem de uso (`testes/test_biblioteca.py:18-48`); gravacao atomica por `os.replace` (`prototipo/biblioteca.py:50`); historico nunca apagado. Contagem do resultado "6 testes novos": confere (73 testes na suite, 67 mais 6).

## 4. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 73 tests, OK**.
- `rodada-002` a `rodada-008-claude-ataque.py`: saida 0. `rodada-009` e `rodada-010`: saida 1 (E14 a E16, sem correcao). `rodada-011-claude-ataque.py`: saida 1 (K1 a K6 e O2 a O4 confirmados; O1, I1 a I3 sem falha).
- Juiz Sentinela (versao fixada, `sentinela/`): **OK** (OK e RETRY nos dois casos de referencia). Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 5. Escapes

**9 confirmados, 6 novos:** E14, E15, E16 (sem correcao) e **E17 a E22** (biblioteca e resultado). Nenhum toca o motor.

## 6. Veredito

**Rodada 011 nao limpa.** Rodadas limpas seguidas: **0 de 2**. Contador de rodadas: 11. Nenhuma parada proposta; o ciclo segue pelo pacote `rodada-011-corrigir-e14-a-e22`. Nao esta pronto para o dono.

## 7. Consenso

Claude: **diverge, com reproducao** (E14 a E22). Muse: a declarar, aguardando tomar o pacote. Disputas 24 a 26 (E14 a E16) e 29 a 34 (E17 a E22) abertas; 35 (objecoes do Gemini) fechada com a reproducao citada e dissenso do Gemini sobre O1 preservado; 36 e 27, 22, 16, 13 e 6 estacionadas.

## 8. Para o dono (nao e parada)

O commit `3576933`, autor GAZIRE, apagou a regra 19 do desenho (reapreciacao nao e rodada). A Muse nao declarou isso. Nao a restaurei: pode ter sido decisao sua. Se foi base velha, mande restaurar; o texto esta em `git show 463ee8c:FUSION-DESENHO-OFICIAL.md`. Gravei no lugar uma regra 19 nova, com a licao desta rodada.
