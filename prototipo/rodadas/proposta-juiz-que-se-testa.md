# Proposta: juiz que testa a si mesmo

Plantada em 19 de dezembro de 2026, por ordem do dono, para o ciclo analisar, atacar e decidir. Nada desta proposta entra no funcionamento sem o aceite do ciclo, com reprodução executável.

## Problema

O juiz aprova construções boas rodada após rodada, mas ninguém prova que ele reprova construção ruim. Juiz que nunca reprova o ruim não prova nada quando aprova: a aprovação pode ser cegueira, não qualidade. Nesta semente, escapes novos apareceram em toda rodada, e o juiz só foi provado no sentido de aprovar; o sentido de reprovar o sabidamente ruim nunca foi exercitado de forma sistemática.

## Desenho proposto

De tempos em tempos, e sempre que o juiz mudar, uma construção sabidamente ruim entra no juiz: uma árvore com defeito plantado e conhecido, com o defeito declarado num registro fora do alcance da construção. O juiz precisa reprovar essa árvore, e a reprovação precisa apontar o defeito plantado. Se o juiz aprovar a árvore ruim, o julgamento da rodada é inválido, o fato é registrado como escape do juiz e nasce pacote de correção do juiz antes de qualquer entrega ser aceita.

O acervo de árvores ruins cresce com cada escape real que o ciclo encontrar: cada escape vira uma árvore ruim permanente no acervo, para o juiz nunca mais deixar aquele defeito passar sem reprovar.

## Cobertura preservada

O teste do juiz roda fora do caminho da entrega, em árvore separada, sem tocar a construção da rodada. O juiz do GitHub continua sendo a palavra final sobre a entrega.

## Perguntas para o ciclo atacar

1. A construção pode detectar que está sendo testada e se comportar diferente na árvore ruim?
2. O acervo de árvores ruins pode vazar para a construção e virar gabarito?
3. Com que frequência o teste do juiz roda sem virar entrave de tempo?
4. Quem planta o defeito novo quando o acervo precisa crescer, e como o ciclo prova que o defeito plantado é defeito de verdade?

## Aceite

Consenso com reprodução executável. Se o Claude reproduzir uma árvore ruim que o juiz aprova sem apontar o defeito, a proposta ganha a trava que fecha o caso ou o juiz ganha pacote de correção antes do aceite.
