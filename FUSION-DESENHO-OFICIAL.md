# FUSION | Desenho oficial

André Luiz Gazire Maia, 17/12/2026. Aprovado pelo dono nesta data.

## O que é

O FUSION liga três IAs em rodadas divergentes automáticas que se
atacam e constroem uma ideia do começo ao fim, a partir de uma
semente plantada pelo dono. Nenhuma IA liga direto para a outra: um
orquestrador faz a ponte. O portal é o GitHub: a semente vira issue,
as rodadas vivem em PR, comentários e checks, e a proteção de branch
segura todos, inclusive as IAs.

O diferencial: a Auditoria Sentinela vai dentro do FUSION, como
juíza embutida de cada rodada. Debate entre IAs já existe; juiz de
código determinístico dentro do processo, não.

## Regra de fronteira

O repositório da Sentinela (gazzire/auditoria-sentinela) não é
alterado pelo FUSION: nada de commit, branch ou mudança lá. O FUSION
é projeto e repositório separados e consome a Sentinela como
dependência em versão fixada, só leitura. A Sentinela evolui no
repositório dela, pelo processo dela.

## Papéis do trio

- **Claude pensa:** desenho, arquitetura, ataque fundo de lógica e,
  no fim, revisão final como divisor de mares para a melhoria.
- **Gemini interpela:** visão de fora, pergunta o que ninguém
  perguntou, ataca a premissa antes e depois da construção.
- **Muse executa e prova:** constrói, roda testes, confere na
  fonte, opera o GitHub. O ataque dela é reprodução, não opinião.

Quem executa não aprova o próprio trabalho. As três se atacam, cada
uma do seu lugar.

## A rodada

1. **Semente fechada:** ideia, invariantes e critério de pronto.
   Sem invariante declarada, o motor não parte.
2. **Claude arquiteta:** desenho quebrado em fatias com interfaces
   fechadas. Quem desenha não constrói.
3. **Gemini interpela o desenho** antes de qualquer código. Defeito
   de premissa morre aqui.
4. **Muse constrói e prova:** fatia por fatia, com testes e
   conferência na fonte.
5. **Ataque cruzado completo:** Claude ataca a construção, Gemini
   ataca o resultado de fora, Muse ataca o desenho com a prova.
   Cada ataque traz reprodução da falha ou declaração explícita de
   nenhuma falha. Alarme falso vira limite declarado, não abre
   rodada.
6. **Conjunto escondido:** parte dos ataques fica guardada e só roda
   no fim, contra o código já corrigido.
7. **Sentinela julga cada rodada**, em versão fixada na semente.
   Escape bloqueia.
8. **Revisão final do Claude:** separa o que está de pé do que
   melhora. A melhoria volta para a rodada e passa pelo ataque dos
   outros dois e pela Sentinela. O revisor final propõe, não decreta.
9. **Consenso:** os três declaram concordância ou divergência.
   Divergência com reprodução reabre a rodada; sem reprodução, vira
   limite declarado com dissenso registrado.
10. **Parada e fusão:** duas rodadas limpas seguidas, conjunto
    escondido limpo e consenso dos três chamam o dono. Fusão e
    publicação só com ordem do dono. Teto de 100 rodadas por semente.

## Variáveis

- **Semente:** ideia em uma frase, invariantes, critério de pronto.
- **Rodada:** formato fechado de ataque, alternância obrigatória.
- **Juiz:** Sentinela em modo fechado, versão fixada por semente.
- **Métrica:** escapes, alarmes falsos e custo por rodada registrados.
- **Parada:** consenso mais duas rodadas limpas, teto de 100, ou
  chamada do dono.

## Base empírica

O mecanismo foi provado à mão em 17/12/2026: 98 arquivos de rodadas
de ataque entre Muse e Claude construíram a Auditoria Sentinela em
um dia, e um gerador de variações achou 52 escapes que três revisões
tinham perdido. O FUSION automatiza o que já funcionou.

## Protótipo

Primeiro passo: uma semente real, motor local de rodadas com
adaptadores por IA, Sentinela de juíza e consenso no fim. Provado
numa semente, o limite abre.
