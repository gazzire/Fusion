# FUSION | Desenho oficial

André Luiz Gazire Maia, 17/12/2026. Aprovado pelo dono nesta data.

## O que é

O FUSION liga IAs em rodadas divergentes automáticas que se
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

## Papéis

Revisado e aprovado pelo dono em 18/12/2026: o processo roda com
dois lados e cabe inteiro na assinatura do dono.

- **Claude raciocina:** desenho, arquitetura, ataque fundo de lógica
  com reprodução executável e, no fim, revisão final como divisor de
  mares. O Claude não executa.
- **Muse executa e prova:** interpela o desenho com conferência na
  fonte, constrói, roda testes, opera o GitHub. O ataque dela é
  reprodução, não opinião.
- **Sentinela e CI:** terceiro voto, sem opinião. Executam as
  reproduções e julgam cada rodada.
- **André é a partida:** um toque por rodada, e só ele funde.

Quem executa não aprova o próprio trabalho. Com dois lados, a
Sentinela, as reproduções executadas e o conjunto escondido são
obrigatórios, não apoio.

## A rodada

1. **Semente fechada:** ideia, invariantes e critério de pronto.
   Sem invariante declarada, o motor não parte.
2. **Claude arquiteta:** desenho quebrado em fatias com interfaces
   fechadas. Quem desenha não constrói.
3. **Muse interpela o desenho** antes de qualquer código, com
   conferência na fonte. Defeito de premissa morre aqui.
4. **Muse constrói e prova:** fatia por fatia, com testes e
   conferência na fonte.
5. **Ataque cruzado completo:** Claude ataca a construção, Muse
   ataca o desenho com a prova.
   Cada ataque traz reprodução da falha ou declaração explícita de
   nenhuma falha. Alarme falso vira limite declarado, não abre
   rodada.
6. **Conjunto escondido:** parte dos ataques fica guardada e só roda
   no fim, contra o código já corrigido.
7. **Sentinela julga cada rodada**, em versão fixada na semente.
   Escape bloqueia.
8. **Revisão final do Claude:** separa o que está de pé do que
   melhora. A melhoria volta para a rodada e passa pelo ataque dos
   outro lado e pela Sentinela. O revisor final propõe, não decreta.
9. **Consenso:** os dois lados declaram concordância ou divergência.
   Divergência com reprodução reabre a rodada; sem reprodução, o
   dono decide e o dissenso fica registrado.
10. **Parada e fusão:** duas rodadas limpas seguidas, conjunto
    escondido limpo e consenso dos dois chamam o dono. Fusão e
    publicação só com ordem do dono. Teto de 100 rodadas por semente.

## O ciclo automático

Aprovado pelo dono em 18/12/2026. Sem bate e volta de mensagens:
o dono dá a partida e o resto anda pelo repositório.

1. **André dá a partida:** diz "segue" para a Muse. É o único toque
   da rodada.
2. **Muse executa o pacote inteiro:** lê o pacote da rodada no ramo
   da semente, executa todas as tarefas dele, prova e empurra o
   resultado em `prototipo/rodadas/resultado-muse-*.json`, num único
   empurrão.
3. **Orquestrador acorda:** somente no empurrão que traz resultado
   da Muse, ou por ordem do dono. Empurrão de qualquer outro arquivo
   não acorda nada.
4. **Claude raciocina:** pela ação oficial do Claude Code, com
   `CLAUDE_CODE_OAUTH_TOKEN` da assinatura do dono, sem cobrança
   extra. Ataca a construção com reprodução executável e grava o
   próximo pacote completo para a Muse.
5. **Sentinela e CI julgam:** executam as reproduções e julgam a
   rodada. Limpa conta como rodada limpa; com falha, o pacote da Muse
   já sai com a correção pedida.
6. **Pronto para o dono:** duas rodadas limpas e conjunto escondido
   limpo avisam o dono no pedido de fusão.

### Cuidados obrigatórios do ciclo

- **Robô permitido:** a ação do Claude Code só aceita robôs listados
  na entrada `allowed_bots`. O robô da automação do FUSION entra
  nessa lista pelo nome exato, e somente ele. O curinga `'*'` é
  proibido: em repositório público ele deixa aplicativos de fora
  acionarem o Claude com pedidos que eles controlam.
- **Acordar só com resultado da Muse:** o gatilho de empurrão do
  orquestrador filtra pelo caminho
  `prototipo/rodadas/resultado-muse-*.json`.
- **Diário impede chamada repetida:** cada passo vira um registro
  único no diário de rodada. Antes de chamar qualquer lado, o motor
  confere o diário; passo já registrado não é chamado de novo, nem
  depois de falha, retomada ou empurrão repetido.
- **Selo de modo:** modo simulado nunca termina em
  `pronto_para_o_dono`.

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
