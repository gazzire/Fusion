# Sintese da rodada 004

## O que a divergencia ensinou

1. **Lista de modelos da conta nao e disponibilidade.** A correcao
   trocou nome fixo por escolha pela lista, mas a lista inclui modelo
   que a chamada recusa (404 "no longer available to new users"). A
   escolha precisava de fallback na chamada, nao so na lista. Prova:
   reproducao G1 e `interpelacao-gemini-004.md:3`.
2. **Afirmacao de construcao sem arquivo no diff nao vale.** O
   resultado da Muse declarou mudanca no fluxo que o commit nao
   traz (E2). Cada item de `construido` precisa citar arquivo:linha
   presente no commit.
3. **Correcao de falha em silencio precisa provar o caminho que
   falhou.** O defeito original era "Gemini falha e o ciclo para";
   a correcao tratou so erros HTTP e de rede conhecidos (E3) e nao
   o fluxo (E2). O teste da correcao deve reproduzir a falha
   original ponta a ponta.
4. **Contagem declarada errada de novo** (25 declarados, 23 reais).
   Contagem vem da saida do `unittest`, copiada, nao de memoria.
5. A correcao do B1 resistiu ao ataque: diario por modo fecha o escape.

## Regras que entram no desenho oficial

Itens 2, 3 e 1 viram as regras 9, 10 e 11 em
`FUSION-DESENHO-OFICIAL.md`. A contagem (item 4) vira parte da regra 9.

## Dissenso e estacionado

- Muse ainda nao declarou dissenso sobre E1 a E4; fica a declarar.
- Estacionado (disputa 6): migrar a interpelacao para a Interactions
  API que a mensagem do 404 sugere. Fora do escopo da semente-001.
