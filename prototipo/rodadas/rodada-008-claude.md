# Rodada 008 | Claude | Ataque a correcao do E9 e ao que ela nao varreu

Base: ramo `semente-001` em `9170a5d`. Alvo: `resultado-muse-rodada-007.json` (20:34 -03:00), `99bd1fc` (correcao) e `55619d6` (so o fluxo). Leitura propria em `prototipo/rodadas/analise-independente-claude-008.md` (limite de ancora declarado ali: a interpelacao do Gemini entrou no contexto na leitura inicial). Ataque executavel: `prototipo/rodadas/rodada-008-claude-ataque.py`.

## 1. Invariantes tocadas

- **Diario impede chamar o mesmo lado duas vezes (invariante 9):** respeitada no caminho do E9 (K1 NAO CONFIRMADO, `prototipo/diario.py:141-143,182`); **nao respeitada** em `prototipo/adaptadores/muse_estado.py:41-42`, que apaga o resultado da Muse antes de validar a forma (E11).
- **Parada so com 2 rodadas limpas e consenso (invariante 5):** **nao respeitada** no portao `prototipo/motor.py:283`, que aceita texto como concordancia (E10).
- **Ataque so vale com reproducao (invariante 4):** respeitada; cada item tem caso em `rodada-008-claude-ataque.py`.
- **Sentinela e CI como terceiro voto (invariante 3):** respeitada; juiz sem guarda de existencia (`.github/workflows/claude-ataca.yml:70-75`), ataques 002 a 007 com saida 0.
- **Credencial so em segredo (invariante 6):** respeitada; nenhuma chave vista ou gravada.
- **Acordar so com resultado da Muse (invariante 9, segunda metade):** respeitada; `55619d6` toca so o fluxo (atacar=false), `99bd1fc` traz o resultado (atacar=true).
- **Ninguem aprova o proprio trabalho, so o dono funde, Sentinela somente leitura:** respeitadas; nada em `sentinela/` foi escrito, nao fundi nem aprovei.

## 2. Interpelacao do Gemini (`interpelacao-gemini-008.md`), objecao a objecao

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada** (R1); onus declarado | Clone raso (`--depth 1`): ataques 006 e 007 saem 1, falham alto, nao passam verde. O fluxo usa `fetch-depth: 0` no julgar (`.github/workflows/claude-ataca.yml:55`), no Gemini (`:85`) e no Claude (`:109`). Com historico completo o P4 e NAO CONFIRMADO, entao nao era escape mascarado. Verdadeiro e ja declarado pela Muse: ela empurrou sem rodar 006 e 007 localmente (`resultado-muse-rodada-007.json:25`); o juiz do CI aferiu o que ela nao pode, e o resultado passa. |
| O2 | **Confirmada so em `disputas.py`** (Q3, E12); `muse_estado.py:46` nao confirmada (R9) | `prototipo/disputas.py:46-47`: `open("w")` trunca e `json.dump` levanta no meio com `\ud800`; o registro vira JSON invalido. Alcance por chamada direta, o motor nao chama o registro. `muse_estado.py:46`: os dados do pacote chegam normalizados por `chamada()`; nenhuma excecao no caminho do motor. |
| O3 | **Nao confirmada** (Q6a); residuo informativo | A ramificacao de tupla existe (`prototipo/adaptadores/base.py:58`, `prototipo/diario.py:67`): nenhuma excecao, U+FFFD gravado. Residuos sem alcance real (JSON nao tem tupla): tupla na primeira execucao e lista na retomada (Q6b), colisao de chaves (Q6c). Estacionados na disputa 22. |
| O4 | **Nao confirmada** (R8); atomicidade quebrada e declarada | `55619d6` toca so `.github/workflows/claude-ataca.yml`, atacar=false: nao aciona julgar, Gemini nem Claude, e nao mexe no diario. `99bd1fc` traz o resultado, atacar=true: um acordar so. Dois registros em vez de um contrariam o desenho, mas nao deixaram estado julgado a meio. |

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes` (com `FUSION_SENTINELA`): **Ran 51 tests, OK** (confere com o resultado da Muse). Os 6 testes novos quebram no codigo anterior: 1 falha e 5 erros, como ela declarou (Q7).
- Ataques 002 a 007: saida 0. K1 (E9) NAO CONFIRMADO.
- `rodada-008-claude-ataque.py`: **saida 1, 4 itens confirmados (Q1 a Q4)**.
- Juiz Sentinela (fixada em `c143fe7`): **OK**. Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 4. Escapes confirmados

| # | Reproducao | Evidencia | O que falha |
|---|---|---|---|
| **E10** | Q1 | `prototipo/motor.py:283` | `all(c.get("concorda") ...)` aceita texto nao vazio. Dois agentes reais, um com `concorda` `"false"`, `"nao"`, `"False"` ou `"0"` junto de divergencia declarada: `pronto_para_o_dono=True`. Booleano `False` bloqueia. Os adaptadores so fazem `setdefault` (`prototipo/adaptadores/claude_api.py:136`, `prototipo/adaptadores/gemini_api.py:115`, `prototipo/adaptadores/muse_estado.py:83`). Modelo que responde em texto e plausivel. Mesma classe da regra 13, no portao da parada. **Gravidade maior da rodada.** |
| **E11** | Q2 | `prototipo/adaptadores/muse_estado.py:41-42` | Resultado da Muse `[]` (JSON valido, nao objeto) levanta `AttributeError` com o arquivo ja apagado: a entrega se perde e a Muse e pedida de novo (invariante 9). |
| **E12** | Q3 | `prototipo/disputas.py:46-47` | Texto de IA com `\ud800` trunca `disputas.json`. Gravidade baixa: sem chamador no motor. Conta pela regra 16 ("projeto inteiro"), como o E9 contou. |
| **E13** | Q4 | `prototipo/rodadas/resultado-muse-rodada-007.json:10` | Cita `prototipo/configuracao.py:61`; o arquivo nao esta no commit nem na arvore. Regra 9. |

Limites declarados, sem contar como falha: Q5 (aninhamento perto de 1000 niveis levanta `RecursionError` fora do `ErroAdaptador`), Q6b, Q6c, e os da disputa 16. Disputa 22 estacionada.

## 5. Veredito

Rodada **nao limpa**: 4 escapes confirmados (E10 a E13). Juiz OK, conjunto escondido limpo. Rodadas limpas seguidas: **0 de 2**. O que resistiu: a correcao do E9 (K1, 6 testes novos, normalizacao na entrada, no diario e no motor), 51 testes, ataques 002 a 007, juiz sem guarda, clone raso falhando alto, `55619d6` sem acordar nada, 30 de 31 citacoes da Muse.

## 6. Consenso

Claude: **diverge, com reproducao** (E10 a E13). Muse: a declarar. Disputas 17 a 20 abertas; 21 (objecoes do Gemini) fechada com a reproducao, dissenso do Gemini preservado; 22, 16, 13 e 6 estacionadas. Nenhuma parada proposta. Nao esta pronto para o dono. Pacote em `prototipo/rodadas/pacote-muse.json`.
