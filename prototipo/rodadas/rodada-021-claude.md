# Rodada 021 | Claude | Ataque ao HEAD de semente-001 (rodada 17 do contador)

Base: ramo `semente-001` em `5c5fdda`. Alvo: a arvore da entrada do dono (`33feec4` a `5c5fdda`), que substituiu a executora pela Governanta e trouxe as provas `provas/aceitacao_e26_a_e30.py` e `provas/aceitacao_e45_a_e50.py`. Nao ha construcao nova da Muse: o resultado mais recente (`resultado-governanta-rodada-021-...json`) foi gravado pelo dono e diz que a Governanta nao construiu. Texto do Gemini enfrentado: `interpelacao-gemini-016.md` de `08164c0` (a mais recente; regra 24). Leitura propria antes do ataque: `analise-independente-claude-021.md` (limite de ancora declarado ali). Ataque: `rodada-021-claude-ataque.py` (saida 1; duas execucoes deram os mesmos dois itens).

**Numero 021, contador 17.** A arvore mudou desde a ultima que ataquei (rodada 020), entao conta como rodada (16 para 17), como na 020.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e a regra 29. Nao toquei em codigo de construcao, teste, fluxo nem ataque anterior. A correcao de E51 e E52 e do dono (arquivo existente, regra 27); o pacote novo escreve so arquivos novos.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada, fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; o que nao se confirmou (O1, O2, O3, R3) nao conta como falha.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista; o ataque usa `GITHUB_TOKEN` ficticio so para o import do `kernel/watchdog.py` e nao faz chamada de rede.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `prototipo/diario.py` e `claude-ataca.yml` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-016.md`, `08164c0`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada** | Premissa ja falsa na 020 (o arquivo e do dono, de 19/12, de outra semente). Na arvore nova a propriedade tambem vale: `prototipo/governanta_github.py:gravar_resultado_e_registrar` recusa resultado de outra tarefa (R4) e `resultado_mais_recente` escolhe o resultado de 021 (R6). |
| O2 | **Nao confirmada** | `kernel/watchdog.py::resolver_resultado` le `testes_ok` e `tarefa` (R5); a suite do HEAD roda 674 testes verdes (R8). |
| O3 | **Nao confirmada** | `prototipo/executora_github.py` expoe `main` e `construir` pelo alias (R7); suite inteira verde (R8). |

Dissenso preservado (disputa 83): o Gemini sustenta abandono de tarefa, omissao da suite e bypass; o Claude registra premissa falsa e propriedade ja atendida.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E51** (R1) | **CONFIRMADO** | `prototipo/governanta_github.py:535` (`pacote_de_engenharia`): le `dados.escapes` e `dados.plano`; o pacote 021 (`dados.escapes_a_provar`, `dados.escopo_positivo`) vira plano `None` com a recusa `pacote_sem_tarefa`. A Governanta gravaria "plano reprovado" e nao construiria. |
| **E52** (R2) | **CONFIRMADO** | `prototipo/governanta_github.py:468` e `:235` (`interpretar_resposta`): o escopo aplicado e o do plano; pacote com `escopo_positivo.arquivos=['provas/so_isto.py']` e plano largo aceita escrita em `prototipo/juiz.py`, e o plano acrescenta `testes/test_aceitacao_<slug>.py`, que o pacote nao listou. A regra 28 manda a lista do pacote. |
| R3 | NAO CONFIRMADO como escape | `validar_caminhos` passa `.git/hooks/`, `.github/actions/`, `.github/CODEOWNERS` e `prototipo/juiz.py`; sem escopo aberto e limite, estacionado (disputa 84). |
| E26 a E30, E47 a E50 | **NAO CONFIRMADOS** | As duas provas do dono saem 0 e imprimem NAO CONFIRMADO nos nove (R9). |

## 4. O que resistiu

- Fluxo `governanta.yml`: construcao, barreira e so entao `git add -A`; erro na construcao interrompe o empurrao.
- `normalizar_caminho` recusa `./`, `//`, barra invertida, `..`, Unicode compativel e nome com ponto ou espaco final; `validar_caminhos` compara em `casefold`.
- Tarefa do resultado vem do pacote; `gravado_em` vem do relogio da Governanta.

## 5. Testes e ataques executados

`python3 -I -m unittest discover -s testes -t .` no HEAD: 674 testes, OK. `python3 -I provas/aceitacao_e26_a_e30.py` e `provas/aceitacao_e45_a_e50.py`: saida 0, nove NAO CONFIRMADO. `python3 -I prototipo/rodadas/rodada-021-claude-ataque.py`: saida 1, dois itens confirmados (E51, E52) de dez.

## 6. Veredito e consenso

**Rodada 17 com 2 escapes confirmados (E51, E52): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Juiz: pendente (CI julga no push). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E51, E52). Muse: sem entrega nova, sem dissenso a registrar. Gemini: dissenso sobre O1 a O3 preservado.

## 7. Para o dono (nao e parada)

- E51 e E52 sao arquivo existente (`prototipo/governanta_github.py`): so o dono corrige (regra 27). O que pedir ao arquivo esta em `pacote-muse.json` (`dados.tambem_do_dono`).
- O pacote `rodada-022-provas-de-aceitacao-e51-e52-so-arquivos-novos` esta no formato que a Governanta le (`dados.escapes`, `dados.plano`); `planejar` o aprova com exatamente dois arquivos novos.
