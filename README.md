# FUSION

[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)](LICENSE)
[![prova semanal](https://github.com/gazzire/fusion/actions/workflows/prova-semanal.yml/badge.svg)](https://github.com/gazzire/fusion/actions/workflows/prova-semanal.yml)

**Última prova semanal:** toda segunda o GitHub roda as suítes de testes do ramo principal e do ramo de construção, prova o juiz Sentinela fixado, lê o estado das rodadas e publica o resultado datado em [provas/ULTIMA.md](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md). Se algo falhar, a prova diz FALHOU.

FUSION liga três IAs em rodadas divergentes automáticas que se atacam e constroem uma ideia do começo ao fim, a partir de uma semente plantada pelo dono. O portal é o GitHub: a semente vira issue, as rodadas vivem em PR, comentários e checks, e a proteção de branch segura todos, inclusive as IAs.

O diferencial é a [Auditoria Sentinela](https://github.com/gazzire/auditoria-sentinela) dentro do FUSION, como juíza embutida de cada rodada. Debate entre IAs já existe; juiz de código determinístico dentro do processo, não.

## Papéis do trio

- **Claude pensa:** desenho, arquitetura, ataque fundo de lógica e, no fim, revisão final como divisor de mares para a melhoria.
- **Gemini interpela:** visão de fora, pergunta o que ninguém perguntou, ataca a premissa antes e depois da construção.
- **Muse executa e prova:** constrói, roda testes, confere na fonte, opera o GitHub. O ataque dela é reprodução, não opinião.

Quem executa não aprova o próprio trabalho. As três se atacam, cada uma do seu lugar.

## A rodada

1. **Semente fechada:** ideia, invariantes e critério de pronto. Sem invariante declarada, o motor não parte.
2. **Claude arquiteta:** desenho quebrado em fatias com interfaces fechadas.
3. **Gemini interpela o desenho** antes de qualquer código.
4. **Muse constrói e prova:** fatia por fatia, com testes e conferência na fonte.
5. **Ataque cruzado completo:** cada ataque traz reprodução da falha ou declaração explícita de nenhuma falha.
6. **Conjunto escondido:** parte dos ataques fica guardada e só roda no fim.
7. **Sentinela julga cada rodada**, em versão fixada na semente. Escape bloqueia.
8. **Revisão final do Claude:** a melhoria volta para a rodada e passa pelo ataque dos outros dois e pela Sentinela. O revisor final propõe, não decreta.
9. **Consenso:** divergência com reprodução reabre a rodada; sem reprodução, vira limite declarado com dissenso registrado.
10. **Parada e fusão:** duas rodadas limpas seguidas, conjunto escondido limpo e consenso dos três chamam o dono. Fusão e publicação só com ordem do dono. Teto de 100 rodadas por semente.

## Regra de fronteira

O repositório da Sentinela não é alterado pelo FUSION: nada de commit, branch ou mudança lá. O FUSION é projeto e repositório separados e consome a Sentinela como dependência em versão fixada, só leitura.

## Como as três IAs se interligam

Nenhuma IA chama outra direto. Um workflow orquestrador chama os lados em sequência, grava estado e rodadas na branch da semente e abre o PR para o dono.

- **Claude:** o adaptador chama a API de mensagens da Anthropic para arquitetar, atacar e revisar. A credencial é o segredo `ANTHROPIC_API_KEY` do repositório, colocado pelo dono.
- **Gemini:** o adaptador chama a API do Google AI Studio para interpelar e atacar premissas. A credencial é o segredo `GEMINI_API_KEY`, chave gratuita colocada pelo dono.
- **Muse:** entra sem chave, pela ponte de estado. O motor grava `prototipo/rodadas/pacote-muse.json`, pausa em `aguardando_muse`, e retoma quando o resultado chega em `prototipo/rodadas/resultado-muse-<tarefa>.json` na branch da semente.

Sem credencial, o motor roda em modo simulado e nomeia o que falta. Com as credenciais nos segredos, o modo `auto` liga a interligação real. Teto de custo, teto de tokens e teto de 100 rodadas param o motor.

## Semente 001

A primeira semente do FUSION é criar todo o processo do FUSION e interligar Claude, Muse e Gemini: `prototipo/sementes/semente-001-fusion.json`.

## Estado

Processo montado em 17/12/2026: motor com fases completas e pausa por estado, adaptadores reais de Claude e Gemini com transporte testado, ponte de estado da Muse, juiz Sentinela fixado no commit `c143fe7`, CI com testes e juiz, e workflow orquestrador. Prova em modo simulado: semente 001 fecha com 2 rodadas limpas, conjunto escondido com 0 escapes em 2 casos e consenso dos três. A interligação real liga quando o dono coloca as credenciais nos segredos do repositório.

## Como rodar a prova

Pré-requisito: a Auditoria Sentinela em uma pasta local ou instalada. Aponte `FUSION_SENTINELA` para a pasta que contém `sentinela.py`, ou deixe os dois repositórios lado a lado.

```bash
cd prototipo
FUSION_SENTINELA=/caminho/para/auditoria-sentinela python3 motor.py sementes/semente-de-prova.json
```

Testes:

```bash
FUSION_SENTINELA=/caminho/para/auditoria-sentinela python3 -m unittest discover -s testes -v
```

## Documentos

- [Desenho oficial](FUSION-DESENHO-OFICIAL.md): a especificação aprovada pelo dono.
- `prototipo/`: motor de rodadas, juiz Sentinela somente leitura, contrato dos adaptadores e semente de prova.

Projeto de André Luiz Gazire Maia ([GAZIRE.inc](https://github.com/gazzire)). Licença [MIT](LICENSE).
