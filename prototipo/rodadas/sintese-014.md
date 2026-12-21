# Sintese da rodada 014 (reapreciacao)

## O que a divergencia ensinou

1. **O Gemini acertou o sintoma do E23 e errou a anatomia de tres outras objecoes.** O1 se confirma e ganhou um angulo que a prova da Muse e a minha anterior nao cobriam: com 50 processos e fichas **distintas**, o numero de `ok` difere do numero de emprestimos no disco em 4 de 5 repeticoes (N1a). Nao e dupla concessao; e escrita aceita e apagada. A prova de concorrencia que o pacote pede (so "exatamente um ok" na mesma ficha) nao pegaria isso depois de um conserto parcial.
2. **O2 afirma o contrario do que o codigo faz.** A objecao diz que o destino e aberto direto e truncado; o codigo grava em `.tmp` e promove por `os.replace` (`prototipo/biblioteca.py:169` a `:172`). Rastreio de `open()` (N2a), `ENOSPC` no meio da escrita (N2b) e processo morto no meio (N2d) deixam o definitivo valido e identico. O defeito real e o do E24: excecao crua e `.tmp` que sobra.
3. **O3 cita as linhas do E25 para descrever outra coisa.** `:325` e `:334` sao `atrasos` e `escolher`, nao o validador. Conferir a linha pelo que ela contem separou as duas coisas: validacao de evidencia robusta (8 de 8 entradas hostis recusadas, so o limite da disputa 41 passa), E25 confirmado nas linhas citadas.
4. **O4 e O5 morrem por execucao**: ataques 002 a 011 saida 0, teste do fluxo verde, motor com `de_pe` em oito tipos anomalos sem excecao e sem abrir o portao.
5. **Um falso positivo meu**, pego antes de entrar no registro: rodei `unittest testes.test_interpelacao_gemini` sob `python -I`, o pacote `testes` nao e achado e o teste "ficou vermelho". Era o comando. A causa e a mesma de ataques anteriores que derivam por ambiente, e vira regra.
6. **Uma observacao que nao e reproducao**: JSON definitivo truncado visto em 1 de 11 repeticoes e em 0 de 5 na execucao final. Registrada como nao reproduzida de forma estavel, nao como escape; o teste barato (c) da regra 22 a cobre.
7. **Sala limpa**: proposta sem codigo nao tem reproducao; a analise acha brechas de desenho (IA nao e "sala limpa" por papel; canal do repositorio; licenca so verificavel no que e identificador; premissa juridica fora do alcance do ciclo). Estacionada.

## Regra permanente

Regra 22 do `FUSION-DESENHO-OFICIAL.md`: prova de concorrencia afirma tres propriedades (mesma ficha, fichas distintas, arquivo valido); ataque que roda teste sob `-I` usa `discover`; objecao com linha se confere pelo conteudo da linha.

## Estacionado

Disputa 44 (sala limpa), disputa 41 e as demais (36, 27, 22, 16, 13, 6) como antes. Regra 19 antiga: decisao do dono pendente.
