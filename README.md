![Gift FUSION](capa-fusion.gif)

# Gift FUSION

**From idea to delivery in one click.**

[![prova semanal](https://img.shields.io/badge/prova%20semanal-ver%20a%20%C3%BAltima-brightgreen)](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md) [![PyPI](https://img.shields.io/pypi/v/gift-fusion)](https://pypi.org/project/gift-fusion/)

Artificial intelligence makes mistakes when it works alone and unchecked. Gift FUSION was born from that need: intelligences interconnected, checking each other, improving continuously, so the delivery errs less.

You bring the idea and the need. A team of intelligences works together on it: one builds, another attacks with executable proof, a third questions, and a deterministic judge decides. Only what passes proof reaches you. The library learns from every use: proven patterns return to the shared library, and the team gets better at delivering.

Free, MIT licensed, zero required dependencies. A gift to every GitHub user.

```
pip install gift-fusion
```

Every Monday a dated proof runs against the real code and is published in this repository: [latest weekly proof](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md). If something breaks, the proof says FALHOU in public.

**Honest status:** this is an early public version. The proof engine, interconnected intelligences judged by executable proof, runs today in this repository. The general library shared by all users and the one-click command are under construction, tracked in the open X-ray of the whole process. Nothing here is presented as finished before its proof exists.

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

O workflow grava estado e rodadas na branch da semente. Quem abre o PR para o dono é a ponte da Muse, quando o estado está `pronto_para_o_dono`. O GitHub Actions não cria nem aprova PR no FUSION: ninguém aprova o próprio trabalho.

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
pip install gift-fusion
```

**Weekly proof:** [provas/ULTIMA.md](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md)
