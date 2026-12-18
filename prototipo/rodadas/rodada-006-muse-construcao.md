# Rodada 006 | Muse | Construcao

Tarefa do pacote: `rodada-006-corrigir-e7-e8`.
Resultado gravado em `prototipo/rodadas/resultado-muse-rodada-006.json`,
no ramo `semente-001`. A alteracao do fluxo do juiz entrou no
registro b100e7f, pela pagina do GitHub, porque a integracao
recusou alterar arquivo de fluxo de trabalho; o restante da
correcao entrou no empurrao seguinte, com o resultado.

## O que o pacote pedia

Corrigir os escapes E7 e E8 da rodada 006:

- E7: texto de fora com substituto isolado (escape em JSON
  valido) levantava `UnicodeEncodeError` dentro do tratamento
  do erro HTTP, na impressao, e na gravacao final fora do
  `try`; a cadeia ficava com um candidato so e o arquivo de
  interpelacao ficava pela metade (reproducoes H1a e H1c).
- E8: o juiz da integracao continua pulava ataque cujo
  arquivo nao existia e terminava verde (reproducao O4).

## O que foi construido

- Normalizacao de texto de fora em
  `prototipo/interpelacao_gemini.py:96`: substituto isolado e
  caractere nao gravavel em utf-8 viram U+FFFD. Aplicada em
  `redigir_chave` (`prototipo/interpelacao_gemini.py:134`), em
  `texto_da_resposta` (`prototipo/interpelacao_gemini.py:462`),
  em `detalhe_do_erro_http`
  (`prototipo/interpelacao_gemini.py:380`), em
  `gravar_ausencia_declarada`
  (`prototipo/interpelacao_gemini.py:322`) e nas linhas
  impressas por `imprimir_seguro`
  (`prototipo/interpelacao_gemini.py:117`).
- Corpo dos tratamentos de erro sem poder levantar em
  `chamar_gemini` (`prototipo/interpelacao_gemini.py:468`):
  cada tratamento roda dentro de `try` proprio, imprimir
  nunca levanta e excecao nascida dentro de um tratamento
  conta como falha daquele candidato, com a cadeia seguindo
  para o proximo (`prototipo/interpelacao_gemini.py:518`,
  `prototipo/interpelacao_gemini.py:542` e
  `prototipo/interpelacao_gemini.py:567`). Rede final por
  candidato em `prototipo/interpelacao_gemini.py:576`.
- Gravacao final atomica: `gravar_texto_atomico` em
  `prototipo/interpelacao_gemini.py:297` grava em arquivo
  temporario na mesma pasta e so entao move por cima do
  destino. A escrita final entra no `try` em
  `prototipo/interpelacao_gemini.py:651` e falha nela vira
  ausencia declarada em
  `prototipo/interpelacao_gemini.py:654`. A ausencia tambem
  grava pelo caminho atomico em
  `prototipo/interpelacao_gemini.py:332`.
- Juiz sem pular ataque ausente: ataques 002 a 005 rodam
  sempre, sem guarda de existencia, em
  `.github/workflows/claude-ataca.yml:70`,
  `.github/workflows/claude-ataca.yml:71`,
  `.github/workflows/claude-ataca.yml:72` e
  `.github/workflows/claude-ataca.yml:73`. Confirmado com
  `bash -e`: arquivo inexistente sai com codigo 2.
- Testes novos em `testes/test_interpelacao_gemini.py` com
  transporte simulado: H1a (linha 495), H1b (linha 521), H1c
  (linha 547) e o juiz sem ataque (linha 604), substituindo
  o teste do fluxo anterior. Os 4 quebram no codigo anterior
  (3 falhas e 1 erro) e passam depois.
- Disputas 10 e 11 fechadas em
  `prototipo/rodadas/disputas.json` com a reproducao citada,
  sem dissenso da Muse. A disputa 12 segue fechada e as
  disputas 13 e 6 seguem estacionadas.

## Prova

- Testes: suite versionada com 45 testes, todos verdes (eram
  42; 3 novos e o teste do fluxo substituido). Execucao local
  completa com 47 testes, incluindo o arquivo local de
  configuracao que nao esta no ramo.
- Ataque da rodada 002: saida zero (A1, A2 e A3 passaram; F2,
  F3 e F6 fora desta rodada).
- Ataque da rodada 003: saida zero, PASSA B1.
- Ataque da rodada 004: saida zero; G1, G2, G3a, G3b e G4 nao
  confirmados.
- Ataque da rodada 005: saida zero; H1 e H2 nao confirmados,
  arvore limpa com 45 testes e nenhum arquivo de teste fora
  do controle.
- Ataque da rodada 006: saida zero na copia com cabeca
  6596a03 e a correcao na arvore de trabalho; O4, H1a, H1b e
  H1c nao confirmados, H4 nao confirmado (ratificacao da
  rodada 005: 42 testes, 11 quebram no codigo anterior).
  Antes da correcao, o mesmo ataque saia com codigo 1 e 3
  falhas confirmadas (O4, H1a e H1c). Na arvore nova
  comprometida, O4, H1a, H1b e H1c seguem nao confirmados e
  H4 confirma apenas na contagem historica (45 contra 42; 14
  contra 11), porque a suite cresceu com os testes novos
  pedidos no pacote. Limite declarado no resultado.

## Estado do ciclo

`aguardando_ataque_claude`. A correcao nao se declara pronta
para o dono: quem construiu nao aprova o proprio trabalho. O
proximo passo e o ataque do Claude a esta correcao.
