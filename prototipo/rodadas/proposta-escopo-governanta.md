# Proposta: escopo travado da Governanta no Porteiro

Plantada pelo dono em 2026-12-20, para o ciclo atacar e julgar.
Nada aqui está aprovado: é proposta, e só entra se sobreviver ao
ataque com prova.

## O flanco

A Governanta constrói dentro do GitHub pela porta do Porteiro.
Hoje a trava dela é uma lista negativa: ela recusa escrever nos
fluxos e no próprio Porteiro. Lista negativa protege o que foi
lembrado de proibir. Se a Governanta errar o território de um
jeito não previsto, a escrita nasce, e só o julgamento de
conteúdo pega depois.

## A evolução proposta

1. Contrato de entrada fechado: quem cria o pacote declara, no
   próprio pacote, a lista de arquivos permitidos e o critério de
   aceitação da tarefa. A Governanta não inventa escopo: ela
   recebe o pedido fechado e entrega dentro dele.

2. Recusa na porta: o Porteiro confere, no registro da escrita,
   se cada arquivo gravado está dentro do escopo declarado pelo
   pacote ativo. Escrita fora do escopo é recusada antes de
   qualquer julgamento de conteúdo.

3. Prova no fechamento: a prova de zero cartão passa a reprovar
   também a escrita fora do escopo declarado, nomeando o arquivo
   e o escopo violado.

## Fronteira rígida entre Porteiro e Sentinela

- Porteiro: barreira de entrada e saída. Quem pode gravar, com
  qual credencial, se houve espera humana, se a gravação nasceu
  do robô, se o território é o declarado.
- Sentinela: conteúdo. O que foi gravado é verdadeiro, tem
  prova, os testes passam, o contrato de dados está íntegro.

Os dois leem o histórico, com perguntas diferentes: o Porteiro
prova nascimento e território; a Sentinela audita afirmação.
Nenhuma peça nova. A casa continua com cinco peças.

## O que o ciclo precisa decidir

- O formato do escopo no pacote: lista de arquivos exatos, ou
  também padrões de pasta com limite?
- Quem declara o escopo quando o pacote nasce de um ataque do
  Claude: o próprio ataque, com o juiz conferindo a declaração
  contra o escape confirmado?
- A Governanta pode pedir ampliação de escopo, ou escopo novo
  exige pacote novo?
- A recusa do Porteiro acontece antes da gravação (a Governanta
  nem grava) ou no registro (grava e a prova reprova)?

## Vetores que o ataque deve tentar

- Caminho com subida de pasta para fora do escopo declarado.
- Ligação simbólica dentro do escopo apontando para fora dele.
- Padrão amplo demais na declaração, que esvazia a trava.
- Lista de escopo vazia, que precisa ser recusada como contrato
  incompleto, nunca lida como permissão total.
- Escopo declarado depois da escrita, tentando cobrir o que já
  nasceu fora.

## Critério de aceitação desta proposta

A proposta só vira construção se o ataque não encontrar escape
com reprodução, e a construção só fecha com testes provando:
escrita dentro do escopo passa; escrita fora do escopo é
recusada nomeando o arquivo; pacote sem escopo declarado é
recusado como contrato incompleto.
