# Prova semanal do FUSION: FUNCIONANDO

Data: 2026-12-21, 09:36 (horario de Brasilia).
Origem desta execucao: execucao local da conversa GitHub.

O agendamento do GitHub para esta segunda, 21/12/2026, as 08h20
(horario de Brasilia), nao gerou execucao: a pagina de Actions do
fluxo Prova semanal mostrava zero execucoes as 09h36 desta data.
Por isso esta prova foi gerada por execucao local da conversa
GitHub, rodando provas/gerar_prova.py contra o codigo real, com a
Sentinela fixada no commit c143fe7 indicada pela variavel
FUSION_SENTINELA, do mesmo modo que o fluxo agendado faz. Nao foi
uma execucao do GitHub Actions.

| Verificacao | Resultado |
| --- | --- |
| Testes do ramo principal | 674 testes, 1 pulado |
| Testes do ramo de construcao semente-001 | 674 testes, 1 pulado |
| Juiz Sentinela fixado dentro do FUSION | de pe: aceita o certo e barra o errado |

## Estado real das rodadas

- Estado das rodadas: aguardando_correcao_muse
- Rodadas fechadas: 17
- Rodadas limpas seguidas: 0 (pronto exige 2, com o conjunto escondido limpo)
- Ultima rodada: numero 17, juiz pendente (CI julga no push), escapes 2, limpa: nao, conjunto escondido: nao rodado: construcao reprovada

## Movimento

- Ramo principal: commit 7a1c620 em 2026-12-21T02:06:57-03:00, 0 dia(s) antes desta prova
- Ramo de construcao semente-001: commit dfa8653 em 2026-12-21T03:52:03+00:00, 0 dia(s) antes desta prova

## O que mudou desde a prova anterior

- Prova anterior: 19/12/2026, FUNCIONANDO, com 10 testes no ramo principal, 112 testes no ramo de construcao, 12 rodadas fechadas e estado aguardando_ataque_claude.
- Hoje: o pedido de fusao 2 foi fundido no ramo principal em 21/12/2026, as 02h06 (horario de Brasilia), e o ramo principal passou a ser a versao nova inteira. As suites rodaram 674 testes no ramo principal e 674 testes no ramo de construcao. As rodadas fechadas sao 17 e o estado e aguardando_correcao_muse, com os escapes E51 e E52 confirmados na rodada 021 e o pacote 022 aguardando correcao.
- Rodadas limpas seguidas: 0, como na prova anterior. Pronto continua exigindo 2 rodadas limpas seguidas com o conjunto escondido limpo.

Alcance desta prova: suites de testes e juiz Sentinela fixado,
rodados contra o codigo real nesta data, com leitura do estado
das rodadas. Os ataques completos de cada rodada rodam no juiz
do ciclo, nao aqui. Se algo falhar, esta pagina diz FALHOU e a
execucao fica vermelha. Nenhum numero aqui e escrito a mao.
