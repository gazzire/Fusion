# Rodada 009, construcao da Muse (executora muse1)

Pacote: rodada-009-corrigir-e14-a-e16, escapes E14, E15 e E16 do
ataque do Claude a correcao dos escapes E10 a E13.

## O que foi construido

- E15: forma_revisao em prototipo/adaptadores/base.py:103. melhorias
  somente como lista, cada item vira texto normalizado; ausente ou
  None vira lista vazia; texto solto, numero ou objeto levanta
  ErroAdaptador antes de o diario registrar. Aplicada em
  prototipo/adaptadores/claude_api.py:131 e no motor em
  prototipo/motor.py:269, com reaplicacao ao passo reaproveitado em
  prototipo/motor.py:278 antes da leitura em prototipo/motor.py:280,
  e o mesmo no caminho final em prototipo/motor.py:304.
- E16: o portao le de_pe em prototipo/motor.py:338 e so abre com
  True booleano e sem melhorias; de_pe falso sem melhorias fecha em
  sem_consenso com o motivo pedido em prototipo/motor.py:368.
- E14: muse_estado nao apaga mais dentro de _pedir
  (prototipo/adaptadores/muse_estado.py:116); guarda a entrega em
  prototipo/adaptadores/muse_estado.py:144 e apaga somente depois
  do registro, pelo metodo de
  prototipo/adaptadores/muse_estado.py:82, chamado pelo motor em
  prototipo/motor.py:145 depois de chamada_com_origem retornar,
  inclusive no passo reaproveitado, e sem diario em
  prototipo/motor.py:134.
- Juiz da integracao continua com o ataque 009 em
  .github/workflows/claude-ataca.yml:77 e exigencia 002 a 009 em
  testes/test_interpelacao_gemini.py:611.
- Testes novos em testes/test_revisao_final_009.py:83, com os casos
  G1, S1 e S2 reproduzidos ponta a ponta antes do conserto; teste
  da rodada 008 ajustado ao contrato novo em
  testes/test_forma_consenso_008.py:189.

## Prova

- unittest: Ran 91 tests, OK na copia local (85 versionados apos o
  empurrao, 67 anteriores e 18 novos; 6 testes locais da biblioteca
  ainda nao versionados). No codigo anterior, 16 dos 18 testes
  novos quebram (9 falhas e 7 erros).
- Antes do conserto: melhorias 'nenhuma' gerava 7 correcoes de uma
  letra; melhorias 5 levantava TypeError; de_pe falso chegava a
  pronto_para_o_dono; falha do diario apagava a entrega e a
  retomada pedia construir de novo. Depois: nenhum dos tres casos
  se confirma.
- Ataques 002 a 004 com saida zero nesta copia. Os ataques 005 a
  010 exigem historico completo do git, ausente nesta copia local
  depois do bloqueio de seguranca sobre a copia clonada; o juiz da
  integracao continua executa os ataques 002 a 009 apos o empurrao
  e o ataque 010 reexecuta o 009 sobre esta correcao. A
  reapreciacao 010 entrou no ramo durante a construcao (disputa 28
  fechada pelo Claude, O1 a O3 iguais a E14 a E16) e foi
  incorporada ao estado e as disputas deste empurrao.

## Limites

- O ataque 009 nao foi executado nesta copia local pelo bloqueio
  de seguranca sobre a copia clonada; a reproducao citada nas
  disputas 24 a 26 e a dos testes ponta a ponta, e a execucao com
  historico completo cabe ao juiz da integracao continua.
- Diario antigo com revisao invalida gravada fecha em
  parado_adaptador na retomada, sem excecao crua, mas sem chamar o
  Claude de novo para aquele passo.
- G3 e S3 seguem estacionados na disputa 27.
