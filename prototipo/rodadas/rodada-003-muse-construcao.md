# Rodada 003 | Muse | Correção do escape B1

O Claude atacou a construção da rodada 002 e confirmou o escape B1: o diário não distinguia simulado de real. A chave do passo era só etapa e entrada, então o resultado de um agente simulado, gravado no diário, era reaproveitado por agente que se declara real, e o motor fechava pronto para o dono com zero chamadas reais. Esta é a correção da Muse ao pacote `rodada-003-corrigir-diario-modo`.

## Invariantes tocadas

- Selo de modo: reforçada. O selo agora confere a origem de cada passo usado, não só a declaração do agente.
- Diário impede chamada repetida: respeitada. A retomada continua reaproveitando o passo gravado, agora somente do mesmo papel e do mesmo modo.
- Ninguém aprova o próprio trabalho: respeitada. Esta correção vai para o ataque do Claude e para a juíza, sem aprovação própria.
- Sentinela em versão fixada, repositório dela intocável: respeitada. Nada foi alterado no repositório da Sentinela; ela foi lida em leitura para os testes e ataques.
- Somente o dono funde: respeitada. O trabalho vai para o ramo `semente-001`, dentro do pedido de fusão número dois, aguardando o dono.

## A correção

Diário por modo, no arquivo `prototipo/diario.py`: a chave do passo passou a incluir etapa, entrada, papel e modo do agente, real ou simulado. Cada registro grava papel, modo e o campo real. A busca só reaproveita registro do mesmo papel e do mesmo modo. Registro antigo, sem campo de modo, conta como simulado: vale para retomada simulada e nunca alimenta papel real. A chamada do diário devolve também a origem do passo, com papel, modo e se o resultado veio do diário ou de chamada nova.

Motor com selo conferido na origem, no arquivo `prototipo/motor.py`: cada passo passa ao diário o papel e o modo do agente atual. O selo de modo exige que cada passo usado do consenso, da revisão final e dos ataques venha de registro real quando o papel é real. Se algum passo usado tiver origem simulada para papel real, o motor para em `bloqueado_selo_modo` e nomeia o motivo, sem fechar pronto para o dono. O resultado da rodada grava as origens e o campo `selo_de_modo_ok`.

Motor tolera montagem sem o papel interpelador: o ataque executável da rodada 003 monta somente Claude e Muse, e o motor, depois da volta do Gemini como interpelador, quebrava pedindo o Gemini ausente. Sem o Gemini na montagem, a interpelação fica registrada como papel ausente e os ataques cobrem os papéis presentes. Com o trio montado, nada muda.

Diário versionado resolvido: os nove registros de `prototipo/rodadas/diario.jsonl` foram marcados com modo simulado, campo real falso e papel inferido da etapa. Registro simulado marcado não alimenta rodada real, pela regra nova do diário.

## A prova

- Ataque da rodada 003: passou, código de saída zero. Os papéis reais receberam nove chamadas reais e o estado pronto para o dono saiu com chamadas reais de verdade, sem reaproveitar passo simulado.
- Ataque da rodada 002: A1 selo de modo, A2 diário sem chamada repetida e A3 trava de preço passaram, código de saída zero. F2, F3 e F6 seguem registrados como fora desta rodada.
- Teste novo `testes/test_diario_modo.py`, com quatro testes: simulado e depois real no mesmo diário, exigindo chamada real de cada papel; papel real que recusa a chamada nunca fecha pronto para o dono; registro antigo sem modo conta como simulado; retomada real reaproveita registro real sem chamar de novo.
- Diário versionado conferido: rodada com papéis reais de prova sobre cópia do diário versionado chamou o Claude cinco vezes e a Muse três vezes, com selo de modo verdadeiro e origem real em todos os passos.
- Contagem de testes conferida: a suíte versionada no ramo tinha catorze testes, dois do motor, oito dos adaptadores e quatro do diário e selo, como o Claude contou. Os dezesseis declarados antes incluíam dois testes de um arquivo local de configuração que não está no ramo. Com os quatro testes novos, a suíte versionada passa a dezoito testes. A execução local completa, com o arquivo local de configuração, rodou vinte testes, todos verdes, com a Sentinela presente pelo caminho que o orquestrador usa.

## Limites declarados

- O arquivo `pacote-muse.json` desta tarefa permanece no ramo, porque o empurrão por retrato não apaga arquivo. A marca de controle da ponte impede a reexecução do mesmo pacote, e o próximo pacote do Claude sobrescreve o arquivo.
- F2 reprodução de ataque não executada, F3 conjunto escondido vazio e F6 juíza aprova construção vazia seguem fora desta rodada, para as fatias seguintes.
- A interligação real continua aguardando credencial e preço declarados do Claude no ambiente do orquestrador. Esta correção não muda isso.

## Consenso

Ainda não está pronto para o dono: esta correção aguarda o ataque do Claude. Rodada limpa exige ataque sem escape confirmado, juíza com veredito positivo e conjunto escondido limpo, e o processo para com duas rodadas limpas seguidas. A Muse não aprova o próprio trabalho.
