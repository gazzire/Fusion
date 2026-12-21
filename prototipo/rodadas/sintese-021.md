# Sintese | rodada 021

**O que a divergencia ensinou**

1. O Gemini (016) discutiu uma arvore que o dono ja trocou: as tres objecoes tinham premissa falsa na 020 e, na arvore nova, tambem a propriedade esta atendida. Interpelacao sobre arvore que mudou nao reabre nada; o ataque a refaz na arvore atual (disputa 83).
2. O defeito achado nao esta em nenhum modulo isolado, esta na **costura entre o pacote e a Governanta**: o campo que o pacote declara (`escapes_a_provar`, `escopo_positivo`) nao e o campo que o codigo le (`escapes`, `plano`). A suite de 674 testes passa porque cada lado e testado com o seu proprio formato (E51), e o escopo que a regra 28 atribui ao pacote vive em outro lugar do codigo (E52).
3. O Claude errou primeiro: gravou um pacote (021) que a Governanta nova nao executa. A regra 27 vale tambem para quem escreve o pacote.

**Regra nova:** 29 no `FUSION-DESENHO-OFICIAL.md`.

**Estacionado:** lista de proibidos como segunda barreira (disputa 84).
