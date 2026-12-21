# Rodada 018 | Claude | Ataque ao HEAD de semente-001 (rodada 14 do contador)

Base: ramo `semente-001` em `3e6a9df`. Alvo: a arvore que a reversao da construcao 017 deixou (`dc3cc06`), e o pacote `rodada-018-escopo-positivo-e-correcao-e26-a-e30`, ainda sem resultado da Muse. Texto do Gemini enfrentado: `interpelacao-gemini-014.md` de `3a7fda8` (tres objecoes; regra 24). Leitura propria antes do ataque: `analise-independente-claude-018.md` (limite de ancora declarado ali). Ataque: `rodada-018-claude-ataque.py` (saida 1).

**Numero 018 e contador 14.** A construcao mudou desde a rodada 017: a arvore deixou de ser a `0e38263` que ataquei e virou a tentativa `bb61916`. Por isso esta **conta como rodada** (contador 13 para 14), nao e reapreciacao.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e a regra 26. Nao toquei em codigo de construcao, em teste nem em arquivo de ataque anterior.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada e fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; cada item tem caso em `rodada-018-claude-ataque.py` e o que nao se confirmou nao conta.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista, nenhuma chamada paga.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 (diario impede chamada repetida) e 10 (`allowed_bots`):** `prototipo/diario.py` e `.github/workflows/claude-ataca.yml` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-014.md`, `3a7fda8`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Confirmada em parte; a premissa de fato nao se confirma** | O arquivo e o estado que ela cita nao existem: `prototipo/rodadas/resultado-muse-semente-fusion-bootstrap-001.json` e `prototipo/estado.json` (R9 INFORMATIVO). Os reais sao `resultado-muse-semente-bootstrap-001.json` (commit `56e9a15`, 19/12 17:39, anterior ao pacote 017) e `prototipo/rodadas/estado.json`. Nao e entrega para o pacote 017: a Muse entregou codigo em `bb61916` e `31af180`. O que **se confirma** e a propriedade que ela queria provar, por outro mecanismo: **R8** `kernel/watchdog.py::pacote_pendente` (linha 102) resolve por nome de arquivo `resultado-muse-{tarefa}.json` e devolve `None` com conteudo de outra tarefa; **R8b** `prototipo/executora_github.py::gravar_resultado_e_registrar` (linha 380) grava o resultado sem fixar `tarefa`. Um arquivo de nome alheio (o caso citado) **nao** fecha a pendencia (R8, segundo campo): item 2 do que ela pede, nao confirmado. E36. |
| O2 | **Nao confirmada** | Probe de `prototipo/disputas.py::_validar_evidencia` no HEAD: aceita `...semente-fusion-bootstrap-001.md:3` e `estado.json:1`; recusa `.md:99999`, `inexistente.md:1`, `/etc/hostname:1` e `.md::simbolo#abc`. Sem erro de parsing em markdown ou json. Unico resto: a mensagem da ultima recusa diz "linha nao numerica", nao "tipo sem suporte" (estacionada, disputa 62). |
| O3 | **Nao confirmada como descrita** | O diff da entrega 017 nao e so markdown: `bb61916` e `31af180` reescreveram codigo e teste. O resultado citado e de 19/12 e nao e entrega do pacote 017. A tese "E26 e E28 seguem quebrados" nao e a que o HEAD mostra (o HEAD captura `UnicodeError` em `prototipo/biblioteca.py::Biblioteca._persistir`); o que o HEAD mostra e E32 a E36. |

**Dissenso preservado (Gemini):** sustenta que a Muse entregou tarefa alheia e sem codigo; o Claude registra premissa de fato falsa (caminhos e data), com o defeito real no portao por nome.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E32** (R1, R2, R5, R7) | **CONFIRMADO** | A reversao `a006f4e` a `7b6f6df` restaurou `31af180^`, que e `bb61916`: 7 de 7 arquivos conferidos identicos a `bb61916` e diferentes de `0e38263`. Suite no HEAD: 181 testes, 10 falhas, 43 erros; na base `0e38263`: 184 OK. `prototipo/biblioteca.py:11` (`from prototipo.erros import`) da `ModuleNotFoundError` sob `python -I`; na base importa. Ataques 002 e 003 saem 1 no HEAD e 0 na base. |
| **E33** (R3) | **CONFIRMADO** | `testes/test_forma_consenso_008.py` 15 para 2 testes; `testes/test_revisao_final_009.py` 19 para 2. O pacote 018 diz "nenhum teste existente pode ser alterado, enfraquecido ou removido; os testes atuais sao o juiz"; os atuais ja foram enfraquecidos. |
| **E34** (R4) | **CONFIRMADO** | `prototipo/motor.py` sem nenhuma `def` (base: `_papeis_reais`, `_teto_estourado`, `_uso_total`, `carregar_semente`, `main`, `rodar`); `testes/test_adaptadores.py` chama `motor.carregar_semente` e sai `AttributeError`. |
| **E35** (R6) | **CONFIRMADO** | `flock`: 8 ocorrencias na base, 0 no HEAD em `prototipo/biblioteca.py` e `prototipo/disputas.py`; `Biblioteca.__init__` mudou de assinatura; regras 19, 21 e 22 ficam sem suporte (os ataques 013 e 016 nem importam o modulo). |
| **E36** (R8, R8b) | **CONFIRMADO** | ver O1. Baixo risco hoje (quem grava e a executora), mas o portao que a regra 17 pede nao le o conteudo. |
| E26 a E30 | **ABERTOS** | Sobre a base valem como descritos no pacote. No HEAD o probe mostra `disputas` recusando `/etc/hostname:1`, linha 0 e linha 99999, e `_persistir` capturando `UnicodeError`: foi a reescrita que "fechou" E26 e E27, ao custo de E32 a E35. Nao conto como fechados nem como escapes novos. |
| Ligacao do escopo positivo ao Porteiro | NAO CONFIRMADO | A Muse ainda nao construiu; so existe a referencia do dono (`referencias-dono/escopo-positivo-referencia.py`). Sem alvo. |

## 4. O que resistiu

- R7 e deliberadamente conservador: so 002 e 003 regridem na copia `git archive` (006, 008 e 009 precisam do `.git`). Na copia com `.git` (`git worktree` em `0e38263`) 002, 003, 005, 006, 007 e 008 saem 0; no HEAD 002, 003 e 005 a 017 saem 1 e so o 004 sai 0. Os ataques 009 a 017 na base nao concluiram nesta rodada (cinco minutos cada); nao os conto.
- Probe de evidencia em markdown e json: NAO CONFIRMADO (O2).

## 5. Testes e ataques executados

`python3 -I -m unittest discover -s testes -t .` no HEAD: 181 testes, FAILED (failures=10, errors=43, skipped=1). Na base: 184 OK. `python3 -I prototipo/rodadas/rodada-018-claude-ataque.py`: saida 1, nove itens confirmados (R1 a R8b).

## 6. Veredito e consenso

**Rodada 14 com 5 escapes confirmados (E32 a E36): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E32 a E36). Muse: a declarar ao entregar o pacote. Gemini: dissenso sobre O1 preservado.

## 7. Para o dono (nao e parada)

1. O revert por commit nao conferiu o hash da base: o ramo esta em `bb61916`, nao em `0e38263`. O pacote `rodada-019` manda a Muse restaurar os dez arquivos listados em `dados.restauracao_da_base` antes de tocar em E26 a E30. A lista de escopo positivo era sua; ampliei `dados.escopo_positivo.arquivos` com esses dez, e a ampliacao precisa da sua aceitacao. Se o Porteiro recusar, a tarefa para no passo 0 e declara o escape aberto.
2. O pacote `rodada-018` nunca foi executado; o nome mudou para `rodada-019` porque o chao mudou (regra 24).
3. Se preferir, a restauracao pode ser feita por voce com um `git checkout 0e38263 -- <dez arquivos>`; eu nao construo.
