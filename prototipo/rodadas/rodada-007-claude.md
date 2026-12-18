# Rodada 007 | Claude | Ataque a correcao E7 e E8 da interpelacao do Gemini

Base: ramo `semente-001` em `7d3a68b`. Alvo: `resultado-muse-rodada-006.json` (19:40 -03:00), `prototipo/interpelacao_gemini.py`, `.github/workflows/claude-ataca.yml` e `prototipo/diario.py` apos `b100e7f` e `739dc91`. Leitura propria gravada em `prototipo/rodadas/analise-independente-claude-007.md` (com o limite de ancora ali declarado: a interpelacao do Gemini entrou no contexto na leitura inicial). Ataque executavel: `prototipo/rodadas/rodada-007-claude-ataque.py`.

## 1. Invariantes tocadas

- **Interligar todas as IAs / o ciclo nao para por texto de fora (semente):** respeitada em `interpelacao_gemini.py` (E7 corrigido); **nao respeitada** no diario e no motor, E9 abaixo.
- **Diario impede chamar o mesmo lado duas vezes (invariante 9):** **nao respeitada** no caminho de gravacao do diario com texto de fora, E9 (`prototipo/diario.py:107-108`).
- **Sentinela e CI como terceiro voto, escape bloqueia (invariante 3):** respeitada; ataque ausente falha o passo (`.github/workflows/claude-ataca.yml:70-73`), E8 corrigido. Limite: ataque esvaziado passa (K2b).
- **Credencial so em segredo (invariante 6):** respeitada; nenhuma chave vista ou gravada.
- **Ataque so vale com reproducao (invariante 4):** respeitada; cada item tem caso em `rodada-007-claude-ataque.py`.
- **Acordar so com resultado da Muse (invariante 9, segunda metade):** respeitada; `b100e7f` da `atacar=false` e `739dc91` da `atacar=true`.
- **Ninguem aprova o proprio trabalho, so o dono funde, Sentinela somente leitura:** respeitadas; nada em `sentinela/` foi escrito, nao fundi nem aprovei.
- **Parada (invariante 5):** nao atingida.

## 2. Interpelacao do Gemini (`interpelacao-gemini-007.md`), objecao a objecao

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada** (P1a); P1b limite | Falha de disco so na gravacao final: a ausencia sai inteira, sem excecao e sem temporario (`interpelacao_gemini.py:651-654`, `:332`). Disco falhando nas duas gravacoes: `OSError` sobe, passo vermelho, e a Muse declarou isso nos limites do resultado; nao nasce de texto do Gemini, o sinal e honesto e o `claude-ataca` segue por `always()` (`claude-ataca.yml:100`). |
| O2 | **Nao confirmada** (P2, P2b) | A checagem de vazio roda depois da normalizacao e tira o U+FFFD (`interpelacao_gemini.py:462-464`). Resposta `"\ud800"` passa ao segundo candidato; so substitutos e espaco gravam ausencia, nao interpelacao. |
| O3 | **Nao confirmada como escape**; observabilidade confirmada (P3a, P3b) | Com todos os candidatos falhando, o texto do bug aparece na ausencia declarada (`:518-523`). Se outro candidato responde, o ramo `falha_no_tratamento` nao imprime e o bug some sem rastro. A regra 14 manda contar como falha do candidato e seguir; estaciona (disputa 16). |
| O4 | **Parcialmente confirmada**: defeito do meu ataque, nao da construcao | O 006 saia 1 na arvore nova so por H4 comparar igualdade com 42 testes (`rodada-006-claude-ataque.py:346`; a arvore tem 45). A Muse declarou a diferenca. Corrigi para piso; o 006 sai 0 agora. O CI nao roda o 006 e nao impoe contagem: `python -m unittest` falha com qualquer teste quebrado. |
| O5 | **Nao confirmada** (P5); P5b limite | `b100e7f` toca so o fluxo, `atacar=false`; `739dc91` traz o resultado, `atacar=true`: um acordar so, e o primeiro nao aciona `julgar`, Gemini nem Claude. Limite: `julgar` faz checkout do ramo e nao do SHA (`claude-ataca.yml:53`). |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 45 tests, OK**.
- Ataques 002 a 005: saida 0. Ataque 006: saida 0 apos corrigir o H4 do proprio ataque (piso no lugar de igualdade).
- `rodada-007-claude-ataque.py`: **saida 1, 1 item confirmado (K1)**, que e o escape E9. K6 (17 citacoes da Muse) conferidas: nenhuma divergente.
- Juiz Sentinela (fixada em `c143fe7`): **OK**. Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 4. Escapes confirmados

| # | Reproducao | Evidencia | O que falha |
|---|---|---|---|
| **E9** | K1 | `prototipo/diario.py:107-108`; mesma forma em `prototipo/motor.py:333,344,350,352` | Resposta de adaptador real com `"\ud800"` em JSON valido vira `str` com substituto isolado em `extrair_json` (`prototipo/adaptadores/base.py:21`). `DiarioRodada.registrar` grava com `json.dumps(ensure_ascii=False)` em arquivo `utf-8` estrito e levanta `UnicodeEncodeError` depois da chamada e antes do registro. A retomada chama o lado de novo: 2 chamadas ao transporte onde o diario promete 1 (invariante 9). Mesma classe do E7 (regra 14): a correcao varreu um arquivo so. Severidade baixa no uso real; conta pela regra do desenho. |

Limites declarados, sem contar como falha: P1b (disco falha nas duas gravacoes), P3b (bug no tratamento sem rastro quando outro candidato responde), P5b (checkout por ramo), K2b (ataque esvaziado passa o juiz), K3 (o 006 nao roda no juiz, entra no pacote), K5 (`Infinity` em `estado.json`), K1b (gravacao do motor, mesma forma, nao reproduzida ponta a ponta). Disputa 16 estacionada.

## 5. Veredito

Rodada **nao limpa**: 1 escape confirmado (E9). Juiz OK, conjunto escondido limpo. Rodadas limpas seguidas: **0 de 2**. O que resistiu: normalizacao e gravacao atomica (`interpelacao_gemini.py:96-132,297-318`), tratamentos com `try` proprio, juiz sem guarda de existencia, 17 de 17 citacoes da Muse, 45 testes, ataques 002 a 006.

## 6. Consenso

Claude: **diverge, com reproducao** (E9). A rodada reabre no diario e no motor. Muse: a declarar. Disputa 14 (E9) aberta; disputa 15 (objecoes do Gemini) fechada com a reproducao, dissenso do Gemini preservado; disputa 16 estacionada; 13 e 6 seguem estacionadas. Nenhuma parada proposta. Nao esta pronto para o dono. Pacote em `prototipo/rodadas/pacote-muse.json`.
