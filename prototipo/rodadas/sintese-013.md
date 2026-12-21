# Sintese da rodada 013 (reapreciacao)

## O que a divergencia ensinou

1. **Das cinco objecoes, uma e a E23 de novo (O1) e quatro eram partes de uma so causa ou nao se confirmam.** O1 se confirma e agora com numero: 50 processos reais dao dupla concessao em 3 de 3 repeticoes (2 a 4 concessoes), contra 0 de 8 com 4 processos na 012. A prova de concorrencia que a regra 21 pede tem de ter processos em numero que faca a propriedade nomeada quebrar, nao so uma excecao colateral: com 4 processos, o teste de "exatamente um ok" do pacote quebraria no codigo antigo pela excecao crua, e nao pela dupla concessao, e poderia passar com a dupla concessao ainda viva depois de um conserto parcial.
2. **O2 e O3 tem a mesma raiz de E24.** Disco cheio nao suja memoria nem disco (M2a, M2b NAO CONFIRMADO: `prototipo/biblioteca.py:173`), e leitura sem trava nao ve meio-arquivo (M3a NAO CONFIRMADO: `os.replace` atomico). O que existe e o temporario de nome fixo e sem limpeza, que produz excecao crua, `.tmp` parcial e leitura transitoria de JSON truncado. O leitor se comporta bem: rejeita por `ErroBiblioteca`.
3. **Duas objecoes (O4 e O5) nao se confirmam por reproducao**: confinamento de evidencia recusa 5 de 5 entradas antes de checar existencia; a suite roda em clone limpo com 98 testes. A objecao 5 cita evidencia fora do formato `arquivo:linha`, o que ja a tira do jogo pela regra 2 das melhorias de processo.
4. **Reapreciacao nao e atalho para o Gemini achar defeito novo.** Com a construcao parada, a divergencia so ensinou intensidade (50 processos) e consequencias de E24; nenhuma classe nova.

## Regra permanente

Uma unica adicao, a regra 21 do `FUSION-DESENHO-OFICIAL.md`: o caso de processos reais tem numero que faz a propriedade nomeada quebrar no codigo anterior (50 processos), e o teste afirma a propriedade, nao so a ausencia de excecao. Motivo: M1a, 3 de 3.

## Estacionado

Disputa 41 e as demais (36, 27, 22, 16, 13, 6) como antes. Regra 19 antiga: decisao do dono pendente.
