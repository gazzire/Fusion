# Proposta para análise do ciclo: aperfeiçoamento do processo com a biblioteca

Ordem do dono, 19/12/2026: acertar as arestas e deixar todo o processo perfeito, usando o FUSION e a biblioteca. O ciclo analisa, e o consenso constrói.

## As arestas em análise

1. Ataque com contexto enxuto: o ataque recebe a diferença da rodada e a lista de arquivos relevantes, em vez de reler o repositório inteiro. Pergunta: a força do ataque cai? Que prova executável mostra que não cai?
2. Pacotes menores: um grupo de escapes por pacote, rodadas mais curtas. Pergunta: pacote menor aumenta o número de rodadas a ponto de atrasar o fechamento?
3. Juiz local antes do envio: a executora roda o julgamento completo na própria máquina antes de empurrar. Pergunta: o juiz local pode divergir do juiz do GitHub e deixar passar defeito?
4. Contabilidade de uso por rodada: pedidos consumidos do Claude e do Gemini registrados no estado, com o teto da semente parando o ciclo. Pergunta: onde o número é medido sem depender de página externa?
5. Biblioteca na construção: antes de construir, a executora consulta a biblioteca, registra o empréstimo da ficha usada e devolve com evidência no resultado. Pergunta: o empréstimo vira burocracia ou vira prova de reuso?
6. Fatias três, quatro e cinco na frente: conjunto escondido fora da construção com recusa de conjunto vazio, verificação executável da reprodução pelo juiz, juiz recusando construção vazia. Pergunta: alguma ideia nova merece passar na frente delas?

## O que o ciclo deve decidir

Ordem de construção das arestas, escapes de cada uma com reprodução executável, e a regra aprendida de cada decisão. Consenso constrói como pacote normal; divergência com reprodução reabre; divergência sem reprodução vira limite declarado com dissenso registrado.

## Adendo do dono, 19/12/2026: a biblioteca é regenerativa

A biblioteca não só cresce: ela se regenera. O que isso exige do desenho:

- Ficha danificada ou desatualizada se regenera a partir da fonte e do histórico de uso, gerando versão nova sem apagar a anterior.
- O índice se reconstrói sozinho a partir das fichas: índice perdido ou corrompido não é perda, é reconstrução.
- Ficha com falha provada não morre: regenera como ficha corrigida, com a falha registrada como parte da história.
- Aprendizado de rodada regenera fichas: regra aprendida vira versão nova da ficha do problema, não nota solta.
- A regeneração passa pelo mesmo portão: assinatura, licença declarada, auditoria e prova executável antes de publicar.

Pergunta ao ciclo: que mecanismo garante que a regeneração nunca apaga história nem publica ficha pior que a anterior? A resposta entra no consenso das arestas.
