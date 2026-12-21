# Rodada 019 | Claude | Ataque ao HEAD de semente-001 (rodada 15 do contador)

Base: ramo `semente-001` em `ad5891a`. Alvo: a construcao `5ef29b0` da executora do GitHub (pacote `rodada-019-restaurar-base-e-corrigir-e26-a-e30`), com resultado em `prototipo/rodadas/resultado-muse-rodada-019-restaurar-base-e-corrigir-e26-a-e30.json`. Texto do Gemini enfrentado: `interpelacao-gemini-015.md` de `ad5891a` (tres objecoes; regra 24). Leitura propria antes do ataque: `analise-independente-claude-019.md` (limite de ancora declarado ali). Ataque: `rodada-019-claude-ataque.py` (saida 1).

**Numero 019, contador 15.** A construcao mudou desde a rodada 018 (`5ef29b0` e novo), por isso **conta como rodada** (14 para 15).

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e a regra 27. Nao toquei em codigo de construcao, teste, fluxo nem arquivo de ataque anterior. O conserto mecanico fica com o dono (pacote, `pre_condicao_do_dono`); simulei o comando num worktree descartavel, sem empurrar.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada, fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; cada item tem caso no ataque; R8b, R12 e a premissa de O1 e O2 nao se confirmaram e nao contam.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista, nenhuma chamada paga minha; o ataque zera `GITHUB_TOKEN` e `GH_TOKEN`. O modelo `openrouter-nemotron-pago` da Muse vem da chain posta pelo dono (`1327e0b`): nao e violacao.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `prototipo/diario.py` e `claude-ataca.yml` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-015.md`, `ad5891a`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Premissa de fato falsa; propriedade confirmada em parte (E44)** | Ela cita `RESULTADO_MUSE::tarefa#semente-fusion-bootstrap-001`. O resultado real da rodada 019 nao tem campo `tarefa` (R11, R13: `None`) e o arquivo que ela nomeia nao existe (R13). A mesma premissa ja tinha sido refutada na 018 (O1 da 014). O que se confirma e a propriedade que ela queria: sem `tarefa` no conteudo, nada confere o resultado contra `estado["tarefa_muse"]` (E36 reaberta como E44). |
| O2 | **Premissa falsa; propriedade confirmada em parte (E44)** | Ela diz que o resultado nao tem evidencia de execucao dos testes. Tem: `saida_testes` traz `Ran 189 tests ... FAILED (failures=7, errors=29)` e `testes_ok: false` (R1). O que e verdade e outra coisa: o campo `testes` diz "Aguardando execucao ... 184+", contrario a saida copiada, e os itens de `construido` nao citam `arquivo:linha` do diff (R11). A objecao cita um `.md` da semente que nao e o `construido` desta entrega (regra 22). |
| O3 | **Confirmada (E37)** | Reproduzida por R1 e R2: a suite sob `python3 -I -m unittest discover` falha (7 falhas, 29 erros) contra 184 OK na base, e 0 de 10 arquivos tem o hash da base. O ato da Muse nao restaurou `0e38263`. |

**Dissenso preservado (Gemini):** sustenta que a entrega e "tarefa alheia" e sem prova de testes; o Claude registra premissa falsa nos dois pontos e confirma o defeito real por outro caminho.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E37** (R1, R2, R3) | **CONFIRMADO** | `prototipo/rodadas/resultado-muse-rodada-019-restaurar-base-e-corrigir-e26-a-e30.json::testes_ok#false`: suite 189 testes, 7 falhas, 29 erros, base 184 OK. 0 de 10 arquivos com o hash de `0e38263`, e o campo `testes` afirma "restaurados". Cinco arquivos de teste com todos os nomes da base ausentes (18, 7, 15, 7, 19). |
| **E38** (R4, R5) | **CONFIRMADO** | `prototipo/biblioteca.py:64` (`_validar_flock`): biblioteca 28 para 12 simbolos, disputas 25 para 7, motor 9 para 7; `fcntl.flock`: 4 na base, 0 no HEAD; `emprestar('VID-1')` duas vezes devolve `True` e `True` sem gravar. |
| **E39** (R6) | **CONFIRMADO** | `.github/workflows/executora.yml:39`: `python -I prototipo/executora_github.py` sai 0 e sem saida; `main` existe na base e nao no HEAD (249 para 37 linhas). O pacote proibia tocar o arquivo. |
| **E40** (R7) | **CONFIRMADO** | `kernel/__init__.py:4`: `import kernel.evidence` e `import prototipo.juiz` saem `ImportError: cannot import name 'collect_symbols'`; base rc 0. |
| **E41** (R8a) | **CONFIRMADO** | `kernel/evidence.py:31` (`verify_evidence`): `/etc/hostname:1` devolve `True`. O resultado confessa que tirou a checagem de arvore "que quebrava testes"; o teste `test_verify_evidence_fora_arvore_projeto` falha mesmo assim. Regressao de E27. |
| **E42** (R9) | **CONFIRMADO** | `erros.py:1` e `prototipo/erros.py` estao em `5ef29b0`, fora de `dados.escopo_positivo.arquivos` e fora da ultima linha de `registro-escritas.jsonl`. |
| **E43** (R10) | **CONFIRMADO** | `.github/workflows/executora.yml:49`: `git push origin HEAD:semente-001` sem ler `testes_ok`; resultado com `testes_ok: false` e 16 `.py` no commit. Causa raiz do HEAD destruido pela segunda vez. Correcao do dono. |
| **E44** (R11) | **CONFIRMADO** | Resultado sem `tarefa`; itens `construido` sem `arquivo:linha`; `testes` contradiz `saida_testes`. |
| E28/E30 deslocamento (R8b) | NAO CONFIRMADO | A impressao do HEAD nao muda com linhas acima do simbolo. Nao conta. |
| Cao de Guarda quebrado (R12) | NAO CONFIRMADO | `python kernel/watchdog.py` nao importa o pacote `kernel`: sem `ImportError` (a saida 1 e do `GITHUB_TOKEN` ausente de proposito). Hipotese minha, descartada. |
| Violacao da invariante 7 pelo modelo "pago" | NAO CONFIRMADO | A chain paga e do dono (`1327e0b`). |
| E26 a E30 | **ABERTOS** | Nenhum fechado: sobre este HEAD a `biblioteca` nem persiste; E27 regrediu (E41). Nao conto como fechados. |

## 4. O que resistiu

- A Muse declarou `testes_ok: false` e nao afirmou verde: o resultado erra em dizer "restaurados", nao em esconder a suite.
- Hash da impressao canonica do simbolo (E28 em parte): o HEAD nao depende de linha (R8b). A reescrita do hash em `kernel/evidence.py::_canonical_ast_sha256` usa `ast.iter_fields`, que e o que a regra 25 pedia; fica registrado sem credito, porque o arquivo todo e reprovado.

## 5. Testes e ataques executados

`python3 -I -m unittest discover -s testes -t .` no HEAD: 189 testes, FAILED (failures=7, errors=29). Na base `0e38263`: 184 OK. `python3 -I prototipo/rodadas/rodada-019-claude-ataque.py`: saida 1, onze itens confirmados (R1 a R7, R8a, R9 a R11; E37 a E44). Simulacao da restauracao num worktree descartavel de HEAD: 184 testes, uma falha (`test_g2_claude_ataca_exige_always_no_if`, de `0301617` do dono, fora da construcao).

## 6. Veredito e consenso

**Rodada 15 com 8 escapes confirmados (E37 a E44): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E37 a E44). Muse: declarou `testes_ok false`; sem dissenso registrado sobre o mérito. Gemini: dissenso sobre O1 e O2 preservado.

## 7. Para o dono (nao e parada)

1. **A causa e estrutural, nao so um modelo ruim:** a executora nao envia o conteudo dos arquivos ao modelo e o fluxo empurra construcao vermelha. Enquanto for assim, qualquer pacote que peca para editar arquivo existente repete a destruicao (segunda vez: `bb61916`, agora `5ef29b0`). O pacote `rodada-020` por isso escreve so um arquivo novo (`provas/aceitacao_e26_a_e30.py`).
2. **Pedido ao dono, antes da proxima rodada:** (a) rodar o comando de `dados.pre_condicao_do_dono.comando` em `pacote-muse.json` (verificado por mim em worktree: 184 testes) e (b) mudar o passo "Gravar a construcao" de `executora.yml` para nao empurrar com `testes_ok` falso. Os dois estao fora do que o Claude ou a Muse podem escrever.
3. **Conflito para decidir:** `0301617` mudou o `if` de `claude-ataca`; o teste da rodada 004 (`test_g2_claude_ataca_exige_always_no_if`) o contradiz. Ratificar o fluxo e mudar o teste, ou voltar o fluxo.
4. Se o dono nao restaurar, o Cao de Guarda ainda dispara a executora para o pacote 020; como ele so escreve arquivo novo, nao piora a arvore.
