# Sintese da rodada 010 (reapreciacao)

## O que a divergencia ensinou

1. **Interpelacao repetida sobre construcao parada nao e rodada.** O Gemini interpelou de novo o resultado 008 sem que a Muse tivesse tomado o pacote; tres das cinco objecoes (O1 a O3) sao o E14, E15 e E16 que ja confirmei. Contar isso como rodada inflaria o contador ou o zeraria sem fato novo. Vira a regra 19 do Desenho.
2. **O Gemini acertou a janela, errou o fio.** O4 e O5 nao se confirmam: a guarda olha o registro mais recente (`.github/workflows/claude-ataca.yml:42`), e o vermelho do ataque 008 era erro de calibragem do atacante, nao escape.
3. **Pacote que bloqueia por um voto tem de dizer o que vale depois da correcao.** Reler o meu pacote achou ambiguidade em `de_pe`: a revisao nao e refeita (`prototipo/motor.py:247`), entao o portao pode ler o voto velho. A resposta segura e bloquear sempre; revisar de novo e melhoria futura.
4. **A prova fraca apontada procede.** O1 do Gemini acusou que `testes/test_forma_consenso_008.py:182` cobre so arquivo malformado, e o teste (d) do pacote ja pede falha de gravacao do diario depois de `_pedir`.

## O que vira regra permanente

Regra 19 em `FUSION-DESENHO-OFICIAL.md`: reapreciacao nao e rodada; pacote com bloqueio por voto diz o que vale apos a correcao.

## O que fica estacionado

Disputa 27 (S3, G3), 22, 16, 13 e 6, sem mudanca. Nova revisao final depois de correcao: melhoria futura, dentro da instrucao 2 do pacote.
