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

## Adendo do dono, 19/12/2026, segunda parte: regeneração sem impacto no funcionamento

Ordem do dono: a regeneração não pode impactar o funcionamento. Se impactar, risca ela do mapa.

Desenho proposto para ela entrar sem atrapalhar:

- Faixa separada: a regeneração roda fora do caminho crítico. Nenhuma rodada espera regeneração para andar.
- Versão fixada por rodada: cada rodada usa a versão da ficha fixada no empréstimo. Regeneração nunca troca a ficha no meio de uma rodada.
- Regeneração em sombra: a versão nova nasce ao lado da atual, roda as mesmas provas que a atual passa, e só é promovida se igualar ou superar a atual nas provas, com evidência. Versão pior fica registrada como tentativa recusada.
- Disparo por evento: falha provada, fonte alterada ou regra aprendida nova. Sem evento, nada regenera.
- Teto de custo: regeneração consome do teto da semente e para no teto, sem travar o ciclo.
- Volta simples: a versão anterior continua no acervo; promover é apontar o índice para a nova, voltar é apontar de volta.

Benefícios reais: ficha acompanha ferramenta que mudou, índice se reconstrói sem perda, falha provada vira ficha melhor em vez de ficha morta.

Impacto real no funcionamento: zero no caminho crítico, porque a rodada trabalha com versão fixada e a regeneração vive na faixa separada. O impacto é só na qualidade do acervo, para cima, porque a promoção exige prova igual ou melhor.

Pergunta ao ciclo: existe caminho executável em que a regeneração em sombra ainda assim atrasa ou corrompe uma rodada? Se existir e não tiver conserto provado, a ideia sai do mapa por veredito do ciclo, como o dono ordenou.

## Critério do dono, 19/12/2026: processo fluido, limpo, sem entraves

A decisão sobre a regeneração é do próprio FUSION, pela análise do ciclo. O critério de aceitação é um só: o processo fica fluido, limpo e sem entraves. Qualquer peça, regeneração incluída, que crie entrave sem conserto provado é cortada do funcionamento pelo veredito do ciclo. O corte é registrado com a reprodução que o justificou, para a ideia cortada não voltar sem prova nova.

## Adendo, 19/12/2026, terceira parte: quatro melhorias de outro nível

1. Regras aprendidas virando conferência automática: cada regra da síntese vira conferência executável que roda antes do ataque. Escape conhecido morre na construção; o ataque gasta força só com defeito novo. Pergunta ao ciclo: regra aprendida pode virar conferência errada e bloquear construção certa? Que prova impede?
2. Juiz que se testa: a cada rodada o juiz roda uma construção sabidamente defeituosa e confirma que reprova. Pergunta: o autoteste pode ser enganado pela própria construção que ele deveria pegar?
3. Ataque só no que mudou: arquivo sem mudança desde a última prova não recebe ataque novo; o diário guarda a prova anterior. Pergunta: mudança em arquivo vizinho pode quebrar arquivo intacto sem o ataque ver?
4. Painel de estado no pedido de fusão: descrição atualizada a cada rodada com rodadas, testes, escapes, regras aprendidas e consumo. Construção de ponte, executada fora do ciclo, sem tocar no julgamento.
