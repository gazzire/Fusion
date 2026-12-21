# Sintese da rodada 008

## O que a divergencia ensinou

1. **A varredura da classe precisa olhar o que a resposta de fora
   decide, nao so onde ela e gravada.** A regra 16 cobriu a
   gravacao (texto com substituto isolado). A rodada 008 achou o
   mesmo defeito de forma no outro fim da cadeia: a resposta que
   decide o portao. `prototipo/motor.py:283` trata texto como
   concordancia (E10), e `prototipo/adaptadores/muse_estado.py:41-42`
   apaga a entrega antes de conferir a forma (E11). Normalizar o
   que entra nao basta; o valor que abre uma porta precisa de tipo
   exato.
2. **Verdade por veracidade e bug de seguranca em portao.** Em Python,
   `"false"` e `"nao"` sao verdadeiros. Todo portao que abre uma
   parada (consenso, selo, escape) compara com `is True` ou valida o
   tipo antes; resposta de IA em texto e a regra, nao a excecao.
3. **Citacao e prova que se confere contra o commit.** A Muse
   citou `prototipo/configuracao.py:61`, arquivo local nao
   versionado (E13). O teste que le o resultado mais recente e
   exige arquivo existente e linha dentro do arquivo prende a
   regra 9 por maquina, nao por revisao.
4. **Objecao do Gemini vale quando aponta o caminho certo, mesmo com
   premissa errada.** O2 acertou `prototipo/disputas.py` (E12) e errou
   `muse_estado.py:46`; O1, O3 e O4 nao se confirmaram, mas o O1
   aponta onus real que o resultado da Muse ja declarava. Separar o
   que se confirma do que fica como limite evitou inflar a rodada.
5. **Falha fechada x forma patologica.** Q5 (aninhamento perto de
   1000 niveis) quebra depois do `json.loads`, mas o motor ja repete
   a chamada em `ErroAdaptador` por desenho; ficou limite, nao
   escape. Reproducao que so prova um desenho ja aceito nao conta.
6. **O processo se protegeu onde pode.** Clone raso falha alto
   (006 e 007 saem 1), `55619d6` nao acordou nada, a contagem de
   testes da Muse (51) e a quebra dos 6 testes no codigo anterior
   conferem. A correcao do E9 esta de pe.

## O que vira regra permanente

Regra 17 no `FUSION-DESENHO-OFICIAL.md`: valor que abre um portao
(consenso, selo, escape, parada) tem tipo exato (`is True`), forma
validada antes de qualquer `.get`, e a entrega de quem executa so
e apagada depois de validada.

## O que fica estacionado

Disputa 22 (Q5, Q6b, Q6c) e disputa 16 (K2b, P3b, P5b, K5, P1b).
