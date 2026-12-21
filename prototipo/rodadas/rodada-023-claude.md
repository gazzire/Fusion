# Rodada 023 | Claude | Ataque ao HEAD de semente-001 (rodada 19 do contador)

Base: ramo `semente-001` em `fe59c61` (arvore do dono, com as correcoes de E51 a E53 de `410b49d`). Comecei em `aa7d055`; o remoto avancou durante o ataque, integrei com rebase e refiz cada item na arvore vigente (regra 29). Alvo: o resultado da Governanta `resultado-governanta-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json` (`testes_ok: false`, `construido: []`), o pacote 023 congelado em `aa7d055`, a correcao do dono e a suite. Nao ha resultado da Muse. Texto do Gemini enfrentado: `interpelacao-gemini-019.md` (a mais recente; regra 24). Leitura propria antes do ataque: `analise-independente-claude-023.md` (limite de ancora declarado ali). Ataque: `rodada-023-claude-ataque.py` (saida 1; quatro escapes confirmados, saida identica em duas execucoes).

**Numero 023, contador 19.** A arvore mudou por mao do dono (`7448338`, `aa7d055`, `410b49d`, `fe59c61`) e ha entrega nova da Governanta, entao conta como rodada.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e regra. Nao toquei em codigo de construcao, teste, fluxo nem na correcao do dono. A correcao de E55 a E57 e do dono (arquivo existente, regra 27). Worktrees temporarias de prova ficaram em `/tmp` e foram removidas.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada e fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; O1, O3, O4 e a correcao de E51 a E53 nao se confirmam e nao contam como falha.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista; o ataque remove `GITHUB_TOKEN` e `GH_TOKEN` do ambiente e nao faz rede. Instalei as duas dependencias declaradas em `pyproject.toml` num venv em `/tmp`, como o CI faz. Nenhuma chamada paga.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `claude-ataca.yml` e `diario.py` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-019.md`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada como defeito da arvore** | `resultado-muse-rodada-023-...json` nao existe (R6); o resultado e da Governanta. Fatos verdadeiros: `construido` vazio, `testes_ok` false, 83260 fichas. A barreira descartou os dois arquivos, ausentes da arvore (R6). As 11 falhas sao ambiente: o `governanta.yml` de `c873e6b` nao instalava os portoes e o do HEAD instala (R5); o resultado traz `failures=11` e a suite do HEAD sem os portoes, na minha execucao local, deu 11 falhas e 2 erros. |
| O2 | **Confirmada em substancia, com outra causa (E54)** | O plano aprovado traz `test_aceitacao_E53` (R3). Nao e alucinacao da Governanta nem da Muse: `pacote_de_engenharia` deriva as fugas de `dados.escapes`, e o pacote 023, escrito por mim, listava E51, E52 e E53 ali enquanto as instrucoes nomeavam so dois testes. Defeito do meu pacote. |
| O3 | **Nao confirmada** | `testes/test_aceitacao_viva.py` nao existe (R6). O teste vive em `testes/test_portoes_conexao_viva.py:142` e nao esta entre as falhas da suite do HEAD (R7). Com `conexao-viva` ausente ele falha; e ambiente. |
| O4 | **Nao confirmada** | `test_1_aplicativo_reunioes_ponta_a_ponta` nao esta entre as falhas da suite com os portoes (R7). |

Dissenso preservado (disputa 89): o Gemini sustenta entrega nula como colapso e plano alucinado; o Claude registra citacoes que nao resolvem, ambiente do fluxo antigo e causa do E53 no pacote. A suite do HEAD agora tem uma falha (E55) que nao e nenhuma das citadas.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| E51 (R1, R12) | NAO CONFIRMADO (corrigido pelo dono) | `prototipo/governanta_github.py:1049` (`pacote_de_engenharia`): campo desconhecido no topo, em `dados`, em `dados.plano` e em `escopo_positivo` recusa nomeando o campo; `escapes_a_provar` vale como `escapes`. Disputa 81 fechada. |
| E52 (R2, R12) | NAO CONFIRMADO (corrigido pelo dono) | Plano largo recusa com `arquivo_fora_do_escopo_do_pacote`; `interpretar_resposta` com escopo do pacote recusa `prototipo/juiz.py`, `./prototipo/juiz.py`, `prototipo//juiz.py` e `provas/so_isto.py/../../prototipo/juiz.py`. Disputa 82 fechada. |
| E53 (R4, R12) | NAO CONFIRMADO (corrigido pelo dono) | `montar_mensagens` envia o codigo dos simbolos citados no plano (`def interpretar_resposta` chega ao modelo). Disputa 85 fechada. |
| **E54** (R3) | **CONFIRMADO**, do pacote do Claude, ja corrigido no pacote 024 | `prototipo/governanta_github.py:904` (`fugas`): o plano do pacote 023 exige `test_aceitacao_E53`, que as instrucoes nao nomeiam. Disputa 88 fechada com a reproducao. |
| **E55** (R7, R9) | **CONFIRMADO, novo, do dono** | `testes/test_escapes_e51_e52_e53.py:62`: `test_pacote_real_da_rodada_021_gera_plano` le `prototipo/rodadas/pacote-muse.json` vigente e espera o pacote 021; suite do HEAD com 1 falha em 787. A falha ja existia em `origin/semente-001` antes do meu commit (conferido em worktree). O pacote 021 congelado em `7bb93db` da exatamente os arquivos que o teste espera. Disputa 90. |
| **E56** (R10) | **CONFIRMADO, novo, do dono** | `prototipo/governanta_github.py:1130` (`planejar`): caminho do plano com `./`, `//`, `..` ou absoluto lanca `CaminhoRepetido`, `SubidaDePasta` e `CaminhoAbsoluto` crus; `main` chama `planejar` sem `try` (`:1330`). A escrita nao fura, so o fluxo cai sem resultado. Disputa 91. |
| **E57** (R11) | **CONFIRMADO, novo, do dono** | `prototipo/governanta_github.py:1049`: `dados.plano.tarefas[0].campo_inventado` e aceito em silencio (plano aprovado, recusas vazias); regra 29. Disputa 92. |
| O1 (R5, R6) | NAO CONFIRMADO | Fluxo antigo sem portoes, HEAD com; barreira funcionou. |
| R8 | NAO CONFIRMADO | Nenhum residuo fora de `prototipo/rodadas/`, do desenho e de `sentinela/`. |

Limite declarado: `saida_testes` do resultado 023 esta cortada em 1000 caracteres; os 26 erros alem das 13 falhas de ambiente (resultado: `errors=28`, baseline 2) nao se enumeram nem se reproduzem, porque os arquivos foram descartados. Nao conta como falha.

## 4. O que resistiu

- Barreira de gravacao: construcao com `testes_ok` falso nao chegou ao ramo.
- A correcao do dono para E51, E52 e E53, atacada por mim em R12 com variacoes de campo e de caminho.
- A escrita fora do escopo: `interpretar_resposta` recusa os caminhos disfarcados que fazem `planejar` quebrar.
- `planejar` aprova o pacote 024 (dois arquivos novos, tres testes iguais aos nomeados nas instrucoes, 6015 caracteres de 8000).

## 5. Testes e ataques executados

`python -I -m unittest discover -s testes -t .` (venv com os dois portoes) em `fe59c61`: 787 testes, 1 falha (E55). Com a fixture da pre-condicao aplicada numa worktree: 787 OK. `python -I prototipo/rodadas/rodada-023-claude-ataque.py`: saida 1; confirmados E54, E55, E56, E57 e a suite (R7, que e o proprio E55); duas execucoes identicas.

## 6. Veredito e consenso

**Rodada 19 com 4 escapes confirmados (E54, E55, E56, E57): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Juiz: pendente (CI julga no push). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E54 a E57). Muse: sem entrega. Gemini: dissenso sobre O1, O3 e O4 preservado; O2 aproveitado como E54.

## 7. Para o dono (nao e parada)

Antes do "segue" para a Muse (pre-condicao, verificada em worktree: 787 testes OK):

1. `mkdir -p testes/dados && git show 7bb93db:prototipo/rodadas/pacote-muse.json > testes/dados/pacote-021.json`
2. Em `testes/test_escapes_e51_e52_e53.py`, `test_pacote_real_da_rodada_021_gera_plano`, trocar `prototipo/rodadas/pacote-muse.json` por `testes/dados/pacote-021.json`.

Correcoes tambem do dono: E56 (`planejar` capturar `EscopoErro` e devolver recusa nomeada) e E57 (recusar campo desconhecido em `dados.plano.tarefas`). Opcional: gravar em `saida_testes` a lista de nomes `FAIL` e `ERROR`. O pacote `rodada-024-provas-e55-a-e57-so-arquivos-novos` passa por `planejar` e grava so as provas de E55, E56 e E57; ate a pre-condicao a suite vermelha reprova qualquer construcao.
