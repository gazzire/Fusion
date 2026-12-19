# Proposta: juiz local sem repetição

Plantada em 19 de dezembro de 2026, por ordem do dono, para o ciclo analisar, atacar e decidir. O critério do dono manda o próprio ciclo cortar o que criar entrave sem conserto provado. A repetição medida abaixo é entrave com causa provada. Nada desta proposta entra no funcionamento sem o aceite do ciclo, com reprodução executável.

## Problema medido

Numa passagem completa do juiz local, ataques dois a quatorze, o ataque nove executa sete vezes contra a mesma árvore de código, cada vez carregando a regressão dos ataques dois a oito e a suíte inteira de testes. Repetir o mesmo ataque contra a mesma árvore não prova nada novo: o resultado é idêntico por construção.

Evidência, nos arquivos de ataque do ramo:

- O ataque dez executa o ataque nove inteiro e depois o ataque oito, na mesma árvore: rodada-010-claude-ataque.py linhas quarenta e nove e noventa e nove.
- O ataque onze executa o ataque nove: rodada-011-claude-ataque.py linha duzentos e vinte e três.
- O ataque doze executa o ataque nove: rodada-012-claude-ataque.py linha duzentos e cinquenta e quatro.
- O ataque quatorze executa os ataques dois a onze em sequência: rodada-014-claude-ataque.py linhas trezentos e sete e trezentos e vinte e dois.
- O próprio ataque nove executa a regressão dos ataques dois a oito e a suíte inteira: rodada-009-claude-ataque.py linhas duzentos e noventa e dois e trezentos e nove a trezentos e onze.

Contagem numa passagem: o ataque nove roda sete vezes, uma vez direto, uma dentro do ataque dez, uma dentro do onze, uma dentro do doze e três dentro do quatorze. Tempos medidos em 19 de dezembro de 2026 pelos batimentos no GitHub: o bloco dos ataques sete a nove levou cerca de dezoito a trinta minutos, e as sete repetições do ataque nove consomem perto de uma hora e três quartos de trabalho repetido numa única passagem. Cada rodada nova adiciona mais repetição, porque cada ataque novo chama os anteriores.

## Desenho proposto

Cada ataque roda uma única vez por árvore de código. O juiz grava, para cada ataque aprovado, a saída completa, o código de saída, a marca da árvore e a marca do arquivo do ataque. Quando um ataque chama outro ataque na mesma árvore, a chamada lê a saída gravada em vez de executar de novo. Se a árvore ou o arquivo do ataque mudar, o registro invalida e o ataque roda de novo.

## Cobertura preservada

Todo ataque continua executando uma vez contra a árvore exata da entrega, e quem consome a saída aninhada lê a mesma saída que leria executando. O juiz do GitHub continua rodando tudo sem registro, como palavra final.

## Perguntas para o ciclo atacar

1. O registro pode ser forjado para aprovar ataque que falharia executando?
2. Ataque que lê estado mutável, como disputas e diário, pode mudar de veredito entre execuções na mesma árvore? Se pode, esse ataque fica fora do registro e continua executando sempre.
3. Ataque que roda em cópia histórica, como o arquivo antigo do ataque nove, fica fora do registro e continua executando?
4. A marca da árvore cobre todos os arquivos que o ataque lê, incluindo arquivos de dados e de estado?

## Aceite

Consenso com reprodução executável, como nas outras propostas. Se o Claude reproduzir um caso em que o registro aprova o que a execução reprova, a proposta cai ou ganha a trava que fecha o caso. Ganho estimado, declarado: cortar seis das sete execuções do ataque nove e as repetições do ataque oito economiza perto de uma hora e três quartos por passagem do juiz, e o ganho cresce a cada rodada nova.
