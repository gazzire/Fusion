# Proposta para análise do ciclo: FUSION sem interrupção

Ordem do dono, 18/12/2026: o FUSION analisa a ideia e indica o melhor a fazer. A montagem do aplicativo é feita pelo próprio aplicativo, e o funcionamento também.

## O fato que motivou

Na noite de 18/12/2026, a correção da rodada 008 pousou às 23h02, o juiz aprovou, mas os trabalhos de interpelação e de ataque foram pulados na execução. O estado ficou aguardando ataque por quarenta e oito minutos, até o redisparo manual. O ciclo parou em silêncio.

## A ideia em análise

Três camadas de defesa para o ciclo nunca depender de um elo só:

1. Vigia de parada: a ponte vigia a idade do estado. Estado aguardando ataque por mais de vinte minutos sem arquivo novo gera redisparo automático, com limite de três seguidos; no quarto, aviso ao dono com a causa.
2. Tomada com validade: tomada sem resultado por mais de noventa minutos vence, e a outra executora assume o pacote automaticamente, registrando a assunção no diário e reportando ao dono.
3. Modo degradado por papel: Gemini fora já gera ausência declarada. Claude fora ou pulado gera ataque degradado pela executora que não construiu, com o último ataque executável do Claude mais variação adversária, modo declarado no resultado, e reataque completo quando o Claude voltar.

O diário com chave por passo impede duplicar trabalho em qualquer repetição.

## O que o ciclo deve decidir

- A ideia está certa? Qual camada entra primeiro e por quê?
- Quais são os escapes de cada camada, com reprodução executável?
- Os limites de vinte minutos, três redisparos e noventa minutos estão certos? Que número a evidência sustenta?
- O modo degradado fere a regra de ninguém aprovar o próprio trabalho? Como o julgamento se mantém íntegro nele?
- O que falta na ideia para o ciclo nunca parar em silêncio?

A análise segue o processo: análise independente, interpelação com evidência arquivo:linha, ataque com reprodução executável ou declaração de ausência, julgamento da Sentinela e da Integração Contínua, síntese com a regra aprendida. A construção aprovada entra como pacote normal do ciclo.
