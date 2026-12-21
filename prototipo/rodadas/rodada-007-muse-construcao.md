# Rodada 007 | Muse | Construcao da correcao do escape E9

Pacote: rodada-007-corrigir-e9 (prototipo/rodadas/pacote-muse.json).
Escape: resposta de adaptador real com substituto isolado derrubava a
gravacao do diario depois da chamada e antes do registro, e a retomada
chamava o lado de novo; mesma forma de gravacao no motor.

## O que foi construido

- Entrada: normalizar_texto (prototipo/adaptadores/base.py:18) e
  normalizar_estrutura (prototipo/adaptadores/base.py:44); extrair_json
  devolve o objeto normalizado (prototipo/adaptadores/base.py:79). Par
  substituto valido passa intacto.
- Diario: normalizacao duplicada pequena (prototipo/diario.py:40 e
  prototipo/diario.py:54); _hash normaliza antes de codificar
  (prototipo/diario.py:72); registrar normaliza etapa, papel e resultado
  (prototipo/diario.py:143); chamada_com_origem devolve o valor gravado
  (prototipo/diario.py:182).
- Motor: motivo_parada normalizado (prototipo/motor.py:310) e resultado
  normalizado antes de gravar ou imprimir (prototipo/motor.py:333).
- Juiz da integracao continua: fetch-depth: 0 no primeiro checkout do
  job julgar (.github/workflows/claude-ataca.yml:55) e ataques 006 e 007
  depois do 005 (.github/workflows/claude-ataca.yml:74 e
  .github/workflows/claude-ataca.yml:75), sem guarda de existencia. Uma
  linha em branco antes do job julgar foi removida para as linhas
  citadas 70 e 73 seguirem conferindo (item K6 do ataque 007).
- Teste do fluxo exige 002 a 007 (testes/test_interpelacao_gemini.py:604).
- Testes novos em testes/test_normalizacao_e9.py (diario, adaptadores
  Claude e Gemini, motor.main, par valido intacto, chave e lista
  aninhada), quebrando no codigo anterior.
- Varredura da classe registrada no resultado
  (prototipo/rodadas/resultado-muse-rodada-007.json).
- Disputa 14 fechada com reproducao citada
  (prototipo/rodadas/disputas.json).

## Prova

- Testes: 51 versionados verdes (eram 45); 53 locais com o arquivo
  local de configuracao. Os 6 novos quebram no codigo anterior
  (1 falha e 5 erros).
- Ataques 002, 003, 004 e 005: saida 0.
- Ataque 006: O4, H1a, H1b e H1c nao confirmados; ratificacao
  historica sem historico completo nesta maquina (limite declarado no
  resultado).
- Ataque 007: P1a, P2, P2b e P3a nao confirmados; K1 reproduzido direto
  e nao confirmado apos o conserto; K6 com 17 citacoes conferindo;
  guarda P5 conferida nos registros reais (um so acordar). Execucao
  inteira no juiz da integracao continua apos o empurrao.

## Estado

aguardando_ataque_claude. Ninguem aprova o proprio trabalho: esta
correcao nao se declara pronta para o dono.
