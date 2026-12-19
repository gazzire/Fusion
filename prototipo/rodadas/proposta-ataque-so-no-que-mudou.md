# Proposta: ataque só no que mudou, com prova do diário

Plantada em 19 de dezembro de 2026, por ordem do dono, para o ciclo analisar, atacar e decidir. Nada desta proposta entra no funcionamento sem o aceite do ciclo, com reprodução executável.

## Problema

Cada rodada nova ataca a construção inteira de novo, incluindo partes que não mudaram desde a rodada anterior e já foram atacadas e aprovadas. Medido em 19 de dezembro de 2026: uma passagem do juiz local leva perto de duas horas, e a maior parte é repetição de ataques sobre código intacto. O custo cresce a cada rodada, porque cada ataque novo se soma aos anteriores sobre a árvore inteira.

## Desenho proposto

O ataque da rodada concentra-se no que a construção tocou e no que a mudança alcança: arquivos alterados, quem chama esses arquivos, quem lê o estado que eles gravam e os invariantes que a mudança pode quebrar. O diário da rodada prova o alcance: cada arquivo fora do alcance declara por que está fora, com a evidência da ausência de ligação com a mudança. O ataque completo sobre a árvore inteira continua rodando em dois momentos: quando o alcance não pode ser provado, e nas rodadas que contam para a declaração de pronto para o dono, onde a limpeza precisa ser provada sobre tudo.

## Cobertura preservada

Nenhuma parte da árvore fica sem ataque na prova final: as rodadas limpas que declaram pronto para o dono atacam a árvore inteira. O juiz do GitHub continua rodando a suíte e os ataques versionados como palavra final sobre a entrega.

## Perguntas para o ciclo atacar

1. Mudança pequena pode quebrar parte distante por estado compartilhado, como disputas, diário e biblioteca? Como o alcance prova que pegou essas ligações?
2. Quem declara o alcance: quem construiu? Se for quem construiu, como o ciclo impede alcance encolhido para fugir do ataque?
3. O diário pode ser forjado para declarar fora do alcance um arquivo ligado à mudança?
4. Ataque concentrado perde escape que só aparece na combinação de duas partes intactas com a parte mudada?

## Aceite

Consenso com reprodução executável. Se o Claude reproduzir um escape fora do alcance declarado que o ataque completo pegaria, a proposta ganha a trava que fecha o caso ou cai. Ganho estimado, declarado: o ataque da rodada comum cai de perto de duas horas para o tempo do alcance provado, e o ganho cresce a cada rodada.
