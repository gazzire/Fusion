# Rodada 001 | Claude | Arquitetura

Semente: semente-001, "Criar todo o processo do FUSION e interligar todas as IAs".
Base lida: ramo `semente-001`, registro `9e03b19`, Sentinela fixada em `c143fe7`.
Data: 17/12/2026. Leitura feita só em modo leitura; nada foi empurrado.

## 1. Invariantes

| Invariante | Estado atual do código | Respeita? |
|---|---|---|
| I1. GitHub é o portal (issue, ramo, PR, checks, proteção) | Ramo e PR existem; proteção da `main` não conferida | Parcial, não conferido |
| I2. Papéis separados, ninguém aprova o próprio trabalho | A Muse entrega o conjunto escondido dentro da própria construção (F3) | Não |
| I3. Sentinela juíza em versão fixada, somente leitura | Fixação por registro correta; juíza aprova construção vazia (F6) | Parcial |
| I4. Ataque só vale com reprodução | Qualquer texto no campo reprodução conta como falha; ninguém executa a reprodução (F2) | Não |
| I5. Paradas: 2 limpas, teto 100, teto de custo | Teto de custo nunca dispara (F5); teto vale por execução, não por semente (F4) | Não |
| I6. Credencial só nos segredos | Nenhuma chave no código; ponte da Muse exige ator `gazzire`, risco de a Muse usar a credencial do dono (L1) | Sim no código, risco declarado |
| I7. Grátis primeiro, simulado diz o que falta | Diz o que falta, mas declara `pronto_para_o_dono` sem nenhuma IA ter rodado (F1) | Não |
| I8. Fusão só pelo André | Orquestrador abre PR, não funde | Sim |

## 2. Entrega: arquitetura proposta

Cinco fatias, cada uma com interface fechada. Quem desenha não constrói.

**Fatia A | Diário de rodada (estado persistente).**
Substitui o "rodar do zero a cada retomada". Cada passo vira um registro imutável em `prototipo/rodadas/diario.jsonl`: `{passo, fase, lado, entrada_hash, saida, uso}`. O motor, ao retomar, relê o diário e pula todo passo já registrado. Resolve F4 e torna o custo acumulado por semente.
Interface: `diario.ler() -> lista`, `diario.gravar(passo)`, `diario.proximo_passo(semente) -> passo`.

**Fatia B | Selo de modo.**
`estado` ganha o campo `modo_efetivo`. Em `simulado`, o estado final máximo é `prova_do_motor`, nunca `pronto_para_o_dono`. Só `real` com os três lados reais pode chegar a `pronto_para_o_dono`. Resolve F1.

**Fatia C | Reprodução executável.**
Campo `reproducao` deixa de ser texto livre e passa a ser `{tipo: "comando" | "caso_sentinela" | "passos", conteudo, esperado}`. Tipos `comando` e `caso_sentinela` são executados pelo próprio motor no CI; só reabre rodada se reproduzir. Tipo `passos` vai para a Muse executar e devolver prova. Reprodução que não reproduz vira alarme falso registrado na métrica. Resolve F2.

**Fatia D | Conjunto escondido de verdade.**
O conjunto sai da semente pública e da construção. Cada atacante deposita casos cifrados em segredo do repositório (`FUSION_ESCONDIDO_<LADO>`), lidos só pelo juiz no fim. No protótipo, basta: o juiz lê os casos da semente diretamente, nunca de `construcao`, e conjunto vazio conta como falha. Resolve F3.

**Fatia E | Juiz com escopo certo e teto de custo real.**
A Sentinela audita respostas de IA; então julga as falas dos três lados em cada rodada (declarações, consensos), não o "texto" da construção. Construção vazia ou sem prova é falha fechada. Preço por modelo vem de tabela versionada no repositório; preço zero em modo real faz o motor recusar partida. Resolve F5 e F6.

Ordem de construção sugerida: A, B, D, C, E. A e B são pré-requisito para qualquer chamada paga.

## 3. Ataque com reprodução

Todas reproduzidas com `repro.py` (anexo ao fim), Sentinela em `c143fe7`, testes atuais verdes (10 de 10).

| Falha | Reprodução | Resultado |
|---|---|---|
| F1. Simulado declara pronto | `motor.rodar(semente, três AgenteSimulado)` | `pronto_para_o_dono`. O `estado.json` commitado no ramo já mostra isso, sem nenhuma IA real |
| F2. Reprodução não verificada | Gemini simulado devolve `reproducao: "confia em mim"` em toda rodada | Roda 100 rodadas e para no teto. Em modo real, uma alucinação queima o orçamento inteiro |
| F3. Escondido nas mãos de quem constrói | Muse devolve construção com `casos_escondidos: []` | `conjunto_escondido` = 0 casos, 0 escapes; motor declara `pronto_para_o_dono` |
| F4. Ponte da Muse em laço | 5 retomadas com AgenteMuseEstado gravando o resultado pedido | Pede `construir, atacar, construir, atacar, construir`; `arquitetar` chamado 5 vezes. Nunca passa da rodada 1 e paga o Claude e o Gemini de novo a cada retomada |
| F5. Teto de custo morto | AgenteClaude com 2 milhões de tokens simulados | `custo_usd = 0.0`, porque o preço padrão é 0 |
| F6. Juiz aprova vazio | `juiz.julgar({"texto": "", "pergunta": ""})` | `OK` |

## 4. Divergências

- Com o desenho oficial, passo 6: discordo de guardar o conjunto escondido na semente. Prova que decide: F3.
- Com a ponte atual da Muse: o orquestrador só aceita ator `gazzire`. Se a Muse empurrar com a própria conta, o workflow falha; se empurrar com a conta do André, ela usa credencial do dono, contra I6. Sem reprodução aqui, porque não conferi as configurações do repositório: vira **limite declarado L1**, a Muse ou o André precisam dizer qual conta ela usa.
- Não conferido: proteção da `main`, existência dos segredos, nome atual do modelo `gemini-2.5-flash`.

## 5. Consenso

Não concordo que a semente esteja pronta para o dono: faltam as fatias A, B, C e D, porque hoje o estado "pronto" é alcançável sem nenhuma IA real e a ponte da Muse não passa da primeira rodada.

## Anexo | repro.py

Arquivo `prototipo/rodadas/rodada-001-claude-repro.py`. Rodar com `FUSION_SENTINELA` apontando para a Sentinela em `c143fe7`: `python3 -I prototipo/rodadas/rodada-001-claude-repro.py`.
