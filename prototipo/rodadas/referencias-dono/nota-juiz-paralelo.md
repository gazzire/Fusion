# Juiz em paralelo: correções e plano de paridade

Referência do dono para o ciclo atacar. Não é código aprovado.
Aplica depois do veredito da primeira construção da Governanta,
na ordem mínima do Degrau 1.

## O gargalo

Os 15 ataques rodam em série num único passo do trabalho
julgar. O tempo da rodada é a soma dos 15. Em matriz paralela
com fail-fast desligado, o tempo passa a ser o do ataque mais
lento, e nenhuma falha fica escondida atrás de outra.

## Correções sobre a referência inicial

1. A prova de zero cartão roda com o token do fluxo no
   ambiente, como no fluxo atual. Sem o token a prova lê a
   interface pública sem autenticação e fica sujeita a limite.
2. A preparação compartilhada é produzida uma vez no trabalho
   base e restaurada somente leitura nos ataques. Guardar
   cache em 15 trabalhos paralelos com a mesma chave cria
   corrida de gravação: o primeiro vence e os demais falham.
3. A chave do cache carrega a cabeça julgada. Dentro do
   arquivo, cada chave de preparação carrega a impressão do
   conteúdo que a gerou: prep, nome e impressão. Versão
   manual sozinha não basta, porque o código muda sem a
   versão mudar.
4. Cache guarda preparação, nunca veredito. Cada ataque roda
   inteiro contra a construção real da rodada. Preparação
   guardada é conteúdo portátil em dados simples, nunca
   caminho de pasta temporária, porque caminho não existe em
   outra máquina.
5. O envelope do cache ganha impressão de integridade sobre
   chave e valor. Escape provado localmente em 2026-12-20:
   valor adulterado no arquivo do cache é aceito sem
   detecção, porque o envelope só confere a chave.
6. O trabalho agregador mantém o nome julgar, que é o nome
   exigido pela proteção do ramo principal. Nenhuma regra de
   proteção muda.

## Plano de paridade

1. Linha de base: uma passagem em série com o mesmo invólucro
   de medição, gerando o relatório de tempo por ataque na
   mesma cabeça.
2. Candidato: o juiz em matriz na mesma cabeça.
3. O comparador da Etapa 2 exige mesma construção, mesmos
   vereditos, mesmas falhas confirmadas e tempos medidos nos
   dois lados.
4. Paridade provada em 3 passagens antes de baixar o teto de
   julgar de 150 para 45 minutos.
5. O pacote do juiz constrói prototipo/preparar_cache_juiz.py
   e a impressão de integridade do envelope, com testes:
   adulteração detectada, chave com impressão errada
   recusada, veredito nunca servido do cache.

## Limite declarado

O ganho da matriz é estrutural e mensurável na primeira
passagem. O ganho do cache de preparação só existe se houver
preparação repetida entre ataques; a medição por ataque da
primeira passagem diz onde ela está. Sem medição, cache é
hipótese, não ganho.
