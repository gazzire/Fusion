# Proposta: regras aprendidas virando conferência automática

Plantada em 19 de dezembro de 2026, por ordem do dono, para o ciclo analisar, atacar e decidir. Nada desta proposta entra no funcionamento sem o aceite do ciclo, com reprodução executável.

## Problema

Cada rodada ensina uma lição: citar a linha exata alterada e nunca a linha um; todo registro carrega o modo de origem; resultado mais recente precisa de itens construídos com evidência. Hoje essas lições vivem em texto e dependem de quem executa lembrar delas. Lição que depende de memória falha de novo: nesta semente, a citação errada parou o juiz mais de uma vez, e o resultado sem itens construídos derrubou as verificações depois de a lição já existir.

## Desenho proposto

Cada regra aprendida vira uma conferência automática executável, rodada antes do envio, no juiz local e no juiz do GitHub. A regra nasce do registro da rodada que a ensinou, com a reprodução do erro original guardada: a conferência precisa reprovar o erro original e aprovar a correção. Regra sem reprodução do erro não entra. O conjunto de conferências cresce a cada rodada, e o resultado da rodada declara quais conferências rodaram e o que cada uma aprovou.

## Cobertura preservada

Conferência automática soma ao juiz, nunca substitui ataque nem interpelação. O juiz do GitHub continua sendo a palavra final.

## Perguntas para o ciclo atacar

1. Conferência automática pode aprovar o erro que ela nasceu para pegar, por defeito dela mesma? Como o ciclo prova que cada conferência reprova o erro original?
2. Regra aprendida errada pode bloquear construção certa? Quem julga a regra quando ela reprova o que o ataque aprova?
3. O conjunto de conferências pode crescer até virar entrave de tempo? Qual é o critério de corte, pelo critério do dono de processo fluido sem entraves?
4. Como a regra nova entra sem o autor da regra aprovar a própria regra?

## Aceite

Consenso com reprodução executável. Cada conferência aceita precisa reprovar a reprodução do erro que a originou e aprovar a correção registrada na rodada.
