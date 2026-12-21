# Sintese da rodada 006

## O que a divergencia ensinou

1. **Caminho de falha inclui o `print` e a gravacao, nao so a
   chamada e a leitura.** A regra 12 foi cumprida para o
   `erro.read()` (E5), mas o `print` seguinte, no mesmo `except`
   (`interpelacao_gemini.py:419-424`), tem o mesmo defeito: excecao
   nascida ali nao e pega pelo `except` irmao. A correcao de uma
   falha precisa varrer todo o corpo do `except`, nao so a linha
   apontada (E7).
2. **Validar a forma nao basta: o conteudo que vai para arquivo e
   saida tambem entra.** `texto_da_resposta` confere tipos
   (`interpelacao_gemini.py:377-382`) e deixa passar texto que o
   arquivo nao consegue gravar (`:521-524`). Gravacao final dentro
   do `try`, texto normalizado antes de imprimir ou gravar (E7).
3. **O juiz que pula o que nao encontra nao julga.** `if [ -f ]`
   (`claude-ataca.yml:70-81`) trata ataque ausente como ataque
   limpo (E8). O Gemini acertou aqui, com a objecao O4, e o
   Claude confirmou com reproducao: dissenso do Gemini a favor.
4. **Objecao sem reproducao fica limite, e os limites ficam no
   registro.** O1, O2a, O3 e O5 do Gemini nao se confirmaram como
   escape; O2b, O3 e O5b ficam como limites declarados e a ideia
   de registrar quem fechou a disputa estaciona (disputa 13).
5. **A prova da Muse resistiu a conferencia.** 42 testes na arvore
   limpa e 11 dos 12 novos quebrando no codigo e no fluxo
   anteriores, como declarado. Atencao de metodo: a contagem so
   reproduz quando o fluxo anterior tambem volta, porque um dos
   testes prende o fluxo e nao o codigo.

## Regras que entram no desenho oficial

Itens 1 e 2 viram a regra 14 e o item 3 vira a regra 15 em
`FUSION-DESENHO-OFICIAL.md`.

## Dissenso e estacionado

- Dissenso do Gemini (disputa 12): sustenta, sem reproducao, que
  o bloqueio do pedido por um modelo nao deveria encerrar a lista
  (O3) e que a redacao falha com chave reservada codificada (O2b).
  Fica como limite. Ganhou a O4.
- Muse ainda nao declarou dissenso sobre E7 e E8.
- Estacionado: disputa 13 (quem fechou a disputa, guarda do
  intervalo do empurrao, repeticao e paginacao da listagem) e
  disputa 6 (Interactions API), fora do escopo.
