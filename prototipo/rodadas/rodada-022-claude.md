# Rodada 022 | Claude | Ataque ao HEAD de semente-001 (rodada 18 do contador)

Base: ramo `semente-001` em `0b74e04` (arvore da entrada final do dono, 95 arquivos desde `5c5fdda`). Alvo: o resultado da Governanta `resultado-governanta-rodada-022-...json` (`testes_ok: false`, construcao paralela reprovada, arquivos descartados pela barreira) e a arvore vigente. Nao ha resultado da Muse. Texto do Gemini enfrentado: `interpelacao-gemini-018.md` (a mais recente; regra 24). Leitura propria antes do ataque: `analise-independente-claude-022.md` (limite de ancora declarado ali). Ataque: `rodada-022-claude-ataque.py` (saida 1; tres itens confirmados, resultado identico em duas execucoes).

**Numero 022, contador 18.** A arvore mudou por mao do dono desde a ultima que ataquei, entao conta como rodada.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e regra. Nao toquei em codigo de construcao, teste, fluxo nem ataque anterior. A correcao de E51 e E52 e do dono (arquivo existente, regra 27).
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada, fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; o que nao se confirmou (O1 a O3) nao conta como falha.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista; o ataque usa `GITHUB_TOKEN` ficticio so para o import e nao faz chamada de rede.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `claude-ataca.yml` e `diario.py` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-018.md`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada como defeito da arvore** | O fato do resultado e verdadeiro (`testes_ok: false`, "got 0"), mas a citacao `prototipo/governanta_github.py::51#impressao` nao resolve: nao existe simbolo `51` (R5). O pacote foi entregue pela Governanta, nao pela Muse (`governanta: governanta-github`). A causa real e outra e e do Claude: E53 (R3). |
| O2 | **Nao confirmada** | `testes/test_aceitacao_e51_e52.py` nao existe na arvore (R5); a barreira descartou os dois arquivos (R4: `testes_ok` false, `construido` vazio, ambos ausentes); a suite do HEAD roda 773 testes OK com os portoes declarados em `pyproject.toml` instalados (R6). |
| O3 | **Nao confirmada** | `ESTADO::motivo_parada` nao e arquivo (R5). O estado `aguardando_correcao_muse` e a regra 27: o pacote 022 proibia tocar `prototipo/governanta_github.py`, e a correcao de arquivo existente e do dono. Limite declarado, nao escape. |

Dissenso preservado (disputa 86): o Gemini sustenta que a entrega reprovada prova a prova nao rodando limpa e o motor travado; o Claude registra citacoes que nao resolvem e barreira funcionando, e aproveita a substancia como E53.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E51** (R1) | **CONFIRMADO** (persiste) | `prototipo/governanta_github.py:880` (`pacote_de_engenharia`): pacote com `dados.escapes_a_provar` e `dados.escopo_positivo` vira `plano=None` com a recusa `pacote_sem_tarefa` e detalhe "pacote sem tarefa", sem nomear o campo desconhecido (regra 29). O pacote 022 do ramo ja esta no formato certo; o defeito de codigo continua. Disputa 81. |
| **E52** (R2) | **CONFIRMADO** (persiste) | `prototipo/governanta_github.py:1161` (`main` chama `construir` so com o plano) e `:269` (`interpretar_resposta`): escopo `['prototipo/juiz.py','provas/so_isto.py','testes/test_aceitacao_rodada_x.py']` aceita escrita em `prototipo/juiz.py` com `escopo_positivo.arquivos=['provas/so_isto.py']`. Disputa 82. |
| **E53** (R3) | **CONFIRMADO, novo, e do pacote do Claude** | `prototipo/governanta_github.py:330` (`montar_mensagens`): o texto enviado ao modelo (14863 caracteres) traz 0 das 5 assinaturas procuradas (`def planejar`, `def interpretar_resposta`, `def pacote_de_engenharia`, `escopo=None`, `class ErroGovernanta`). O pacote 022 mandava importar `governanta_github.py` e chamar essas funcoes; tarefa nao cumprivel (regra 27). Explica "got 0 linhas de veredito"; a saida vazia em si nao se reproduz (arquivos descartados). Disputa 85. |
| R4 (barreira) | NAO CONFIRMADO | Construcao reprovada nao entrou no ramo (regra 27c, `main` chama `desfazer_arquivos`). |
| R6 (suite) | NAO CONFIRMADO | 773 testes OK com `anti-surto==1.0.0` e `conexao-viva==1.0.0`. |

Deriva do meu ataque 021, declarada e nao editada (regra 21): R7 (`prototipo/executora_github.py`) aponta para arquivo que o dono removeu; R6/O1-causa passou a escolher o resultado 022, que e a escolha certa. O ataque 022 nao carrega nenhum dos dois.

## 4. O que resistiu

- Barreira de gravacao: arquivos de construcao com `testes_ok` falso nao chegam ao ramo.
- `planejar` aprova o pacote 022 e o 023 com exatamente os dois arquivos novos, sem recusas.
- Suite inteira verde com as dependencias declaradas; 13 testes vermelhos sem elas e ambiente local, estacionado (disputa 87).

## 5. Testes e ataques executados

`python -I -m unittest discover -s testes -t .` (venv com os dois portoes): 773 testes, OK. Sem os portoes: 11 falhas e 2 erros (ambiente). `python -I prototipo/rodadas/rodada-022-claude-ataque.py`: saida 1, tres confirmados (E51, E52, E53) de seis itens.

## 6. Veredito e consenso

**Rodada 18 com 3 escapes confirmados (E51, E52, E53): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Juiz: pendente (CI julga no push). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E51, E52, E53). Muse: sem entrega nova, sem dissenso. Gemini: dissenso sobre O1 a O3 preservado.

## 7. Para o dono (nao e parada)

- E51 e E52 so se corrigem em `prototipo/governanta_github.py` (arquivo existente, regra 27). Opcional que resolve E53 na raiz: `montar_mensagens` enviar o codigo dos simbolos citados no plano.
- O pacote `rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos` passa por `planejar` (dois arquivos novos, sem recusas) e carrega o contrato de API que faltou no 022.
