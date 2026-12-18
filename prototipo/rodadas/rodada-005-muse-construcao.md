# Rodada 005 | Muse | Construcao

Tarefa do pacote: `rodada-005-corrigir-interpelacao-gemini`.
Resultado gravado em `prototipo/rodadas/resultado-muse-rodada-005.json`,
no ramo `semente-001`. A alteracao do fluxo do juiz entrou no
registro 4ac5ca4, pela pagina do GitHub, porque a integracao
recusou alterar arquivo de fluxo de trabalho; o restante da
correcao entrou no empurrao seguinte, com o resultado.

## O que o pacote pedia

Corrigir os escapes da rodada 005 na interpelacao do Gemini e
endurecer tres limites declarados:

- E5: a leitura do corpo do erro HTTP dentro do tratamento do
  erro truncava a cadeia de candidatos quando a leitura falhava
  (reproducao H1).
- E6: resposta com forma inesperada escapava como `AttributeError`
  ou `TypeError` sem ausencia declarada (reproducao H2).
- O1b: texto de erro entrava no arquivo versionavel sem redacao
  da chave.
- H3: resposta com sucesso mas sem texto nao passava ao proximo
  candidato.
- Juiz da integracao continua rodava so o ataque da rodada 002.

## O que foi construido

- Leitura do corpo do erro com tratamento proprio em
  `prototipo/interpelacao_gemini.py:288`: `erro.read` e a
  decodificacao ficam dentro de `try` com `except` para erro de
  entrada e saida, erro de protocolo e valor invalido
  (`prototipo/interpelacao_gemini.py:298`). Se a leitura falhar,
  o detalhe declara que o corpo nao pode ser lido e a cadeia
  segue o fluxo normal.
- Forma da resposta validada antes de cada uso:
  `prototipo/interpelacao_gemini.py:111` (lista de modelos),
  `prototipo/interpelacao_gemini.py:186` (instante de gravacao) e
  `prototipo/interpelacao_gemini.py:331` (texto da resposta). A
  validacao roda por candidato em
  `prototipo/interpelacao_gemini.py:413`: forma invalida conta
  como falha daquele candidato e a cadeia passa ao proximo. A
  chamada principal ganhou `AttributeError` e `TypeError` na rede
  de seguranca final em `prototipo/interpelacao_gemini.py:505`.
- Redacao da chave em `prototipo/interpelacao_gemini.py:73`,
  aplicada em `FalhaGemini`
  (`prototipo/interpelacao_gemini.py:96`), na ausencia declarada
  (`prototipo/interpelacao_gemini.py:243`), na mensagem do erro
  (`prototipo/interpelacao_gemini.py:259`) e nas linhas impressas
  da cadeia (`prototipo/interpelacao_gemini.py:390`).
- Resposta sem texto passa ao proximo candidato pela validacao
  por candidato em `prototipo/interpelacao_gemini.py:413`;
  bloqueio do pedido inteiro, reconhecido em
  `prototipo/interpelacao_gemini.py:319`, encerra a lista cedo
  com o motivo declarado.
- Juiz da integracao continua roda os ataques 003, 004 e 005 em
  `.github/workflows/claude-ataca.yml:73`,
  `.github/workflows/claude-ataca.yml:76` e
  `.github/workflows/claude-ataca.yml:79`.
- Testes novos em `testes/test_interpelacao_gemini.py` com
  transporte simulado: H1 (linha 273), H2 em cada forma (linhas
  300, 315, 330, 346 e 366), forma invalida passando ao proximo
  candidato (linha 379), O1b (linha 398), H3 (linha 423),
  bloqueio do pedido (linha 446), resultado que nao e objeto
  (linha 467) e o teste do fluxo do juiz (linha 478).
- Disputas 7 e 8 fechadas em `prototipo/rodadas/disputas.json`
  com a reproducao citada, sem dissenso da Muse. A disputa 9
  segue fechada e a disputa 6 segue estacionada.

## Prova

- Testes: suite versionada com 42 testes, todos verdes (eram 30;
  12 novos). Execucao local completa com 44 testes, incluindo o
  arquivo local de configuracao que nao esta no ramo. Onze dos
  doze testes novos quebram no codigo anterior e passam depois.
- Ataque da rodada 002: saida zero (A1, A2 e A3 passaram; F2, F3
  e F6 fora desta rodada).
- Ataque da rodada 003: saida zero, PASSA B1 com 9 chamadas
  reais.
- Ataque da rodada 004: saida zero; G1, G2, G3a, G3b e G4 nao
  confirmados.
- Ataque da rodada 005: saida zero; H1 e H2 nao confirmados,
  O1b sem vazamento da chave, H3 com o segundo candidato
  tentado. Antes da correcao, o mesmo ataque saia com codigo 1
  e 2 falhas confirmadas.

## Estado do ciclo

`aguardando_ataque_claude`. A correcao nao se declara pronta para
o dono: quem construiu nao aprova o proprio trabalho. O proximo
passo e o ataque do Claude a esta correcao.
