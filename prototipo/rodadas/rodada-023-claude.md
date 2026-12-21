# Rodada 023 | Claude | Ataque ao HEAD de semente-001 (rodada 19 do contador)

Base: ramo `semente-001` em `aa7d055`. Alvo: o resultado da Governanta `resultado-governanta-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json` (`testes_ok: false`, `construido: []`), o pacote 023 congelado em `aa7d055`, o fluxo `governanta.yml` e a arvore vigente. Nao ha resultado da Muse. Texto do Gemini enfrentado: `interpelacao-gemini-019.md` (a mais recente; regra 24). Leitura propria antes do ataque: `analise-independente-claude-023.md` (limite de ancora declarado ali). Ataque: `rodada-023-claude-ataque.py` (saida 1; tres itens confirmados, saida identica em duas execucoes).

**Numero 023, contador 19.** A arvore mudou por mao do dono desde a ultima que ataquei (`7448338` portoes nos fluxos, `aa7d055` base da prova de zero cartoes) e ha entrega nova da Governanta, entao conta como rodada.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; gravei analise, ataque, documentos, disputas, estado, pacote e regra. Nao toquei em codigo de construcao, teste nem fluxo. A correcao de E51 e E52 e do dono (arquivo existente, regra 27).
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` segue nao rastreada e fora do commit.
- **4 (ataque so vale com reproducao):** respeitada; O1, O3 e O4 nao se confirmam e nao contam como falha.
- **5 (parada):** nenhuma parada proposta; limpas seguidas 0.
- **6 e 7 (credencial, assinatura):** nenhuma chave vista; o ataque remove `GITHUB_TOKEN` e `GH_TOKEN` do ambiente e nao faz rede. Nenhuma chamada paga.
- **8 (fusao so do dono):** nao fundi nem aprovei.
- **9 e 10 (diario, `allowed_bots`):** `claude-ataca.yml` e `diario.py` fora do alvo; nao reapreciados.

## 2. Objecoes do Gemini (`interpelacao-gemini-019.md`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada como defeito da arvore** | `resultado-muse-rodada-023-...json` nao existe (R6); o resultado e da Governanta. Fatos verdadeiros: `construido` vazio, `testes_ok` false, 83260 fichas. A barreira descartou os dois arquivos, ausentes da arvore (R6). As 11 falhas sao ambiente: o `governanta.yml` de `c873e6b` nao instalava os portoes e o do HEAD instala (R5); com eles a suite do HEAD tem 773 testes OK (R7). Sem eles, na minha execucao local: 11 falhas e 2 erros, e o resultado traz `failures=11`. |
| O2 | **Confirmada em substancia, com outra causa (E54)** | O plano aprovado traz `test_aceitacao_E53` (R3). Nao e alucinacao da Governanta nem da Muse: `pacote_de_engenharia` deriva as fugas de `dados.escapes`, e o pacote 023, escrito por mim, listava E51, E52 e E53 ali enquanto as instrucoes nomeavam so dois testes. Defeito do meu pacote. |
| O3 | **Nao confirmada** | `testes/test_aceitacao_viva.py` nao existe (R6). O teste vive em `testes/test_portoes_conexao_viva.py:142` e passa dentro da suite de 773 OK (R7). Com `conexao-viva` ausente ele falha; e ambiente. |
| O4 | **Nao confirmada** | `test_1_aplicativo_reunioes_ponta_a_ponta` passa na suite com os portoes (R7). Sem eles falha igual no baseline local. Nao ha diagnostico a pedir. |

Dissenso preservado (disputa 89): o Gemini sustenta entrega nula como colapso e plano alucinado; o Claude registra citacoes que nao resolvem, ambiente do fluxo antigo e causa do E53 no pacote.

## 3. Ataque a construcao: escapes

| Item | Veredito | Evidencia |
|---|---|---|
| **E51** (R1) | **CONFIRMADO** (persiste) | `prototipo/governanta_github.py:880` (`pacote_de_engenharia`): pacote sintetico com `dados.escapes_a_provar` e `dados.escopo_positivo` vira `plano=None` com `pacote_sem_tarefa`, sem nomear o campo desconhecido (regra 29). Disputa 81. |
| **E52** (R2) | **CONFIRMADO** (persiste) | `prototipo/governanta_github.py:269` (`interpretar_resposta`): com `escopo_positivo.arquivos=['provas/so_isto.py']` aceita escrita em `prototipo/juiz.py`, porque o escopo aplicado e o do plano. Disputa 82. |
| **E54** (R3) | **CONFIRMADO, novo, do pacote do Claude** | `prototipo/governanta_github.py:904` (`pacote_de_engenharia`, `fugas`): o plano do pacote 023 exige `['test_aceitacao_E51','test_aceitacao_E52','test_aceitacao_E53']`; as instrucoes nomeiam so os dois primeiros. Disputa 88, fechada com a reproducao. |
| E53 (R4) | NAO CONFIRMADO | O contrato do pacote 023 chega inteiro ao modelo (`g.planejar(pacote: dict)`, `ErroGovernanta`, `escopo_do_plano`; pacote de 5196 de 8000 caracteres). A raiz (`montar_mensagens` nao envia o codigo do alvo) segue como melhoria do dono, disputa 85 aberta. |
| O1 (R5, R6) | NAO CONFIRMADO | Fluxo antigo sem portoes, HEAD com; barreira funcionou. |
| O3-O4 (R7) | NAO CONFIRMADO | Suite 773 OK. |
| R8 | NAO CONFIRMADO | Nenhum residuo fora de `prototipo/rodadas/`, do desenho e de `sentinela/`. |

Limite declarado: `saida_testes` do resultado esta cortada em 1000 caracteres; os 26 erros alem das 13 falhas de ambiente (resultado: `errors=28`, baseline 2) nao se enumeram nem se reproduzem, porque os arquivos foram descartados. Nao conta como falha.

## 4. O que resistiu

- Barreira de gravacao: construcao com `testes_ok` falso nao chegou ao ramo.
- `planejar` aprova o pacote 024 com os dois arquivos novos e os dois testes.
- Suite do HEAD verde (773) com `anti-surto==1.0.0` e `conexao-viva==1.0.0`.
- O contrato do pacote 023 roda ao pe da letra sem token e sob `-I`.

## 5. Testes e ataques executados

`python -I -m unittest discover -s testes -t .` (venv com os dois portoes): 773 testes, OK. `python -I prototipo/rodadas/rodada-023-claude-ataque.py`: saida 1, tres confirmados (E51, E52, E54) de oito itens, duas execucoes identicas.

## 6. Veredito e consenso

**Rodada 19 com 3 escapes confirmados (E51, E52, E54): construcao nao limpa.** Rodadas limpas seguidas: **0 de 2**. Conjunto escondido nao rodado (construcao reprovada). Juiz: pendente (CI julga no push). Nenhuma parada proposta. Nao esta pronto para o dono.

Claude: **diverge, com reproducao** (E51, E52, E54). Muse: sem entrega. Gemini: dissenso sobre O1, O3 e O4 preservado; O2 aproveitado como E54.

## 7. Para o dono (nao e parada)

- E51 e E52 so se corrigem em `prototipo/governanta_github.py` (arquivo existente, regra 27); sem isso o ciclo repete provas que confirmam o mesmo defeito.
- Melhorias opcionais: `montar_mensagens` enviar o codigo dos simbolos citados no plano (E53 na raiz); gravar em `saida_testes` a lista de nomes `FAIL` e `ERROR`, nao so os 1000 ultimos caracteres.
- O pacote `rodada-024-provas-e51-e52-contrato-coerente-so-arquivos-novos` passa por `planejar` (dois arquivos novos, dois testes, sem recusas). O chao mudou (portoes nos fluxos), por isso o nome novo (regra 28).
