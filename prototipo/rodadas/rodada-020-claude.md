# Rodada 020 | Claude | Ataque ao HEAD de semente-001 (rodada 16 do contador)

Base: ramo `semente-001` em `08164c0`. Alvo: a arvore que o PR 22 (`621db1a`, reversao de `5ef29b0`) deixou, e o pacote `rodada-020-provas-de-aceitacao-e26-a-e30-so-arquivo-novo`, ainda sem resultado da Muse. Texto do Gemini enfrentado: `interpelacao-gemini-016.md` de `08164c0` (tres objecoes; regra 24). Leitura propria antes do ataque: `analise-independente-claude-020.md` (limite de ancora declarado ali). Ataque: `rodada-020-claude-ataque.py` (saida 1; duas execucoes seguidas deram os mesmos onze itens).

**Numero 020, contador 16.** A arvore mudou desde a ultima que ataquei como construcao (`5ef29b0`, rodada 019): voltou a ser a tentativa `bb61916`, que ja atacara na 018. Por isso conta como rodada (15 para 16). Nao ha construcao nova da Muse.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e a regra 28. Nao toquei em codigo de construcao, teste, fluxo nem ataque anterior; o conserto mecanico fica com o dono. As worktrees do ataque sao descartaveis e saem no fim.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada, fora do commit, so lida por link.
- **4 (ataque so vale com reproducao):** respeitada; todo item tem caso no ataque; o que nao se confirmou (O1, O2, O3, premissas) nao conta como falha.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista; o ataque zera `GITHUB_TOKEN` e `GH_TOKEN` e nao faz chamada de rede.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `prototipo/diario.py` e `claude-ataca.yml` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-016.md`, `08164c0`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Premissa falsa; propriedade confirmada em parte (E49)** | Ela diz que a Muse largou a tarefa 020 e emitiu `semente-fusion-bootstrap-001`. O arquivo `resultado-muse-semente-bootstrap-001.json` e do dono, de 19/12 (anterior ao pacote 020), de outra semente; nenhum pacote do historico cita essa tarefa; nao existe resultado da Muse para 020 (ataque, item O1). A propriedade (rejeitar resultado com `tarefa` diferente da do estado) e verdadeira: R7 e R8 mostram que a executora grava a `tarefa` do modelo e o Cao de Guarda fecha a pendencia pelo nome do arquivo. |
| O2 | **Premissa falsa; propriedade confirmada em parte (R10)** | O arquivo citado nao e entrega de teste; as 7 falhas e 29 erros eram de `5ef29b0`, revertida. A suite do HEAD traz 9 falhas e 43 erros (R1). Verdade parcial: nenhum portao le `testes_ok` (so o gravador o cita) e o fluxo empurra sem le-lo (E43). |
| O3 | **Premissa falsa; propriedade confirmada (E45)** | `executora_github.py::main` existe e os cinco modulos importam (item O3 do ataque). Confirmado por R1 e R2: a base nao foi restaurada, e o HEAD e `bb61916`. Nao ha "bypass" da Muse: a causa e a reversao do PR 22. |

**Causa das tres premissas erradas (E50):** `resultado_mais_recente` devolve o arquivo do dono porque ordena por `gravado_em` escrito dentro do arquivo; a entrega mais nova (`resultado-muse-017.json`) nao traz o campo (R9, R9b). A executora tambem nao o grava.

**Dissenso preservado (Gemini):** sustenta que a Muse abandonou a tarefa, omitiu a suite e tentou bypass; o Claude registra premissa falsa nos tres pontos e confirma as propriedades por outro caminho (disputa 79).

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E45** (R1, R2) | **CONFIRMADO** | `prototipo/motor.py:1`: 12 de 12 arquivos conferidos com o hash de `bb61916`, 0 de 10 com o de `0e38263`; suite do HEAD 181 testes, 9 falhas, 43 erros; base 184 OK. A reversao do PR 22 repetiu a regra 26. |
| **E46** (R3, R3b) | **CONFIRMADO** (defeito do meu pacote) | `prototipo/rodadas/pacote-muse.json:5`: o comando de pre-condicao do pacote 020 sai 128 no HEAD (`git rm erros.py prototipo/escopo_positivo.py`, que o HEAD nao tem). O comando novo roda rc 0 e deixa 184 testes com uma falha (G2, do dono). |
| **E47** (R4, R5) | **CONFIRMADO** | `prototipo/executora_github.py:155` (`validar_caminhos`): `./kernel/porteiro.py`, `kernel//porteiro.py`, `./.github/workflows/...` e `.github//workflows/...` passam; `aplicar_arquivos` regrava `kernel/porteiro.py` e `estado.json` (`pronto_para_o_dono`). |
| **E48** (R6) | **CONFIRMADO** | `prototipo/executora_github.py:166` (`interpretar_resposta`): resposta com cinco arquivos fora do `escopo_positivo` e aceita; a funcao so recebe `texto`. |
| **E49** (R7, R8) | **CONFIRMADO** | `prototipo/executora_github.py:380` e `kernel/watchdog.py:102`: `tarefa` do resultado vem do modelo (ou falta); `pacote_pendente` devolve `None` com resultado de tarefa alheia e `testes_ok` false. Reabre E36 e E44. |
| **E50** (R9, R9b) | **CONFIRMADO** | `prototipo/interpelacao_gemini.py:274` (`resultado_mais_recente`): escolhe o documento do dono de 19/12; o mais novo no git e `resultado-muse-017.json`. |
| **E43** (R10) | **CONTINUA ABERTO** | `.github/workflows/executora.yml:49`: push sem ler `testes_ok`. Correcao do dono. |
| E26 a E30 | **ABERTOS** | Nenhum fechado: sem base restaurada nao se corrige. |
| Fechadas: E39, E40 (disputas 65, 66) | **FECHADAS** | `executora_github.py::main` existe e os modulos importam (O3 do ataque); a construcao `5ef29b0` que as causou foi revertida. |

## 4. O que resistiu

- `main`, `construir`, `chamar_modelo` e `rodar_testes` voltaram a `prototipo/executora_github.py` (conteudo de `43d9f6f`); `import kernel.evidence`, `prototipo.juiz`, `motor`, `biblioteca` e `disputas` funcionam com `sys.path` explicito.
- O Cao de Guarda ainda so dispara a executora para o pacote pendente; o pacote 021 escreve so arquivos novos.
- A premissa de E47 que parecia mais grave (`.github/workflows/` regravado) nao foi provada de ponta a ponta: o GitHub costuma recusar o `git push` de arquivo de fluxo feito com `GITHUB_TOKEN`, mas nao reproduzi isso. O ataque so afirma o que provou (`kernel/porteiro.py` e `estado.json` regravados).

## 5. Testes e ataques executados

`python3 -I -m unittest discover -s testes -t .` no HEAD: 181 testes, FAILED (failures=9, errors=43, skipped=1). Na base `0e38263`: 184 OK. Com o comando novo de pre-condicao num worktree descartavel de HEAD: 184 testes, uma falha (`test_g2_claude_ataca_exige_always_no_if`, de `0301617`). `python3 -I prototipo/rodadas/rodada-020-claude-ataque.py`: saida 1, 11 itens confirmados (R1 a R10 mais R9b; E45 a E50 e E43).

## 6. Veredito e consenso

**Rodada 16 com 6 escapes confirmados (E45 a E50): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E45 a E50). Muse: sem entrega nova, sem dissenso a registrar. Gemini: dissenso sobre O1, O2 e O3 preservado.

## 7. Para o dono (nao e parada)

1. **Restaurar a base por hash, nao por reversao.** O comando novo esta em `pacote-muse.json` (`dados.pre_condicao_do_dono.comando`), verificado em worktree. O PR 22 devolveu `bb61916` pela segunda vez.
2. **Executora e fluxo (arquivos existentes, so do dono):** `executora.yml` nao empurrar com `testes_ok` falso (E43); `validar_caminhos` por caminho normalizado, `interpretar_resposta` por escopo, `gravar_resultado_e_registrar` gravando `tarefa` e `gravado_em`, `pacote_pendente` lendo o conteudo, `resultado_mais_recente` ordenando pelo git (E47 a E50). A proposta de cada um esta em `dados.tambem_do_dono`.
3. **Conflito a decidir:** `0301617` e o teste da rodada 004 (G2), como na 019.
4. Se o dono nao fizer nada, o Cao de Guarda dispara a executora para o pacote 021, que so escreve dois arquivos novos em `provas/`; E47 diz que um modelo ainda poderia escrever fora, e por isso a ordem dos pedidos acima importa.
