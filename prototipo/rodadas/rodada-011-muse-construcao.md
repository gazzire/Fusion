# Rodada 011, construcao da Muse (executora muse1)

Pacote: rodada-011-corrigir-e14-a-e22, escapes E14 a E22. A correcao
E14 a E16 ja tinha sido entregue na rodada 009; esta construcao
confirma E14 a E16 de pe, fecha o motivo do esclarecimento da rodada
010 e constroi E17 a E22 da biblioteca.

## O que foi construido

- E18: escrita da biblioteca recarrega o disco antes de decidir e de
  gravar em prototipo/biblioteca.py:175; emprestimo concorrente da
  mesma ficha levanta ErroBiblioteca e nenhuma escrita se perde.
  Teste em testes/test_biblioteca.py:69.
- E19: novo estado montado em copia, gravado, e memoria trocada so
  depois em prototipo/biblioteca.py:163; falha de gravacao nao muda
  memoria nem disco. Teste em testes/test_biblioteca.py:86.
- E20: tipos validados em prototipo/biblioteca.py:63 e em
  prototipo/biblioteca.py:72, forma fechada do arquivo em
  prototipo/biblioteca.py:80 e leitura convertendo arquivo ilegivel
  em ErroBiblioteca em prototipo/biblioteca.py:147. Teste em
  testes/test_biblioteca.py:109.
- E21: formato em ASCII com fim absoluto em prototipo/biblioteca.py:44
  e conferencia da evidencia na arvore em prototipo/biblioteca.py:252,
  com raiz configuravel; comando exige saida registrada. Teste em
  testes/test_biblioteca.py:153.
- E22: registrar_ficha so troca o campo informado em
  prototipo/biblioteca.py:192; licenca omitida preserva a anterior e
  o historico fica intacto. Teste em testes/test_biblioteca.py:183.
- E17: regra 20 da biblioteca no desenho oficial em
  FUSION-DESENHO-OFICIAL.md:239 e conferencia de citacao para todo
  resultado em testes/test_forma_consenso_008.py:320, com linha do
  diff ou marca de cobertura em testes/test_forma_consenso_008.py:326.
- Juiz da integracao continua com os ataques 010 e 011 em
  .github/workflows/claude-ataca.yml:78 e em
  .github/workflows/claude-ataca.yml:79, exigencia 002 a 011 em
  testes/test_interpelacao_gemini.py:613.
- E16, esclarecimento da rodada 010: de_pe diferente de True bloqueia
  sempre, com o mesmo motivo, a partir da condicao em
  prototipo/motor.py:366. Teste em testes/test_revisao_final_009.py:241.
- Cobertura E14 a E16: forma_revisao em prototipo/adaptadores/base.py:103,
  aplicada em prototipo/adaptadores/claude_api.py:131 e em
  prototipo/motor.py:269; portao le de_pe em prototipo/motor.py:338;
  apagamento depois do registro em prototipo/adaptadores/muse_estado.py:82,
  chamado em prototipo/motor.py:128.

## Biblioteca consultada

Indice de 593 fichas lido e busca por problema executada. Fichas
emprestadas para a rodada 11 e devolvidas com evidencia: PRG-007
(plano antes do codigo), evidencia prototipo/biblioteca.py:175, e
PRG-005 (teste que quebra antes), evidencia testes/test_biblioteca.py:69.
Registro em ~/workspace/fusion/ponte/biblioteca-rodada-011.json.

## Prova

- unittest: Ran 98 tests in 0.597s, OK, copiado da saida do unittest
  nesta copia local. Os 6 testes novos de comportamento quebram no
  codigo anterior: Ran 6 tests, FAILED (failures=3, errors=3).
- Antes do conserto: ataque 011 com K1 a K6 CONFIRMADO. Depois: K1,
  K2, K3 e K3b NAO CONFIRMADO; o ataque quebra na linha 138 do K4 por
  calibragem, declarada nos limites do resultado, e os casos K4, K5
  e K6 estao reproduzidos nos testes novos.
- Ataques 002, 003 e 004 com saida zero nesta copia. Ataque 009 com
  G1, S1 e S2 NAO CONFIRMADO; ataque 010 com O1 a O4 NAO CONFIRMADO.
  Itens de calibragem G5 do 009, H6 do 010 e O1 do 011 declarados nos
  limites do resultado, com reproducao, sem edicao dos arquivos do
  Claude. Ataques 005 a 009 exigem historico completo do git, ausente
  nesta copia local; o juiz da integracao continua executa apos o
  empurrao.

## Limites

- A regra 19 antiga apagada pelo commit 3576933 nao foi restaurada,
  por falta de ordem do dono.
- Disputas 29 a 36 nao estavam no registro local; foram abertas e
  fechadas ou estacionadas neste empurrao com evidencia e reproducao.
- A biblioteca continua fora do ciclo do motor (disputa 36
  estacionada, proposta da biblioteca publica em ritmo proprio).

- Fluxo do juiz recusado com 403 no empurrao unico; entrega sem o fluxo em 236d41f, linhas dos ataques 010 e 011 prontas na fonte local aguardando empurrao pela pagina do GitHub.
