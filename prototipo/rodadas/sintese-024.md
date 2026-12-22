# Sintese | rodada 024

O que a divergencia ensinou:

1. **A construcao cumpriu o pacote que escrevi, e o pacote tinha furos.** Tres dos quatro pontos do Gemini (O2, O3, O4) reproduzem um efeito real, mas o efeito e literalmente o que o pacote 024 mandou ("CONFIRMADO se lancar", "senao NAO CONFIRMADO", testes que nao afirmam o veredito). Ao classificar uma reproducao, a pergunta e de quem e o texto que a produz: reproducao que segue o contrato e falha do contrato, e o ataque a registra como limite do pacote.
2. **Prova de escape tem tres saidas, nao duas.** Confirmado, nao confirmado e nao rodou sao estados distintos, e o codigo de saida os separa. `sys.exit(1)` incondicional apaga a diferenca e transforma a prova em semaforo sempre vermelho.
3. **Item de `construido` sem linha numerica passa pelo fluxo porque nada o confere.** A forma so existe no prompt (`governanta_github.py:389`); o fluxo copia o que o modelo diz (`:900`). Instrucao no prompt nao e validacao.
4. **Citacao de objecao a arquivo que nao existe (`RESULTADO DA MUSE::`) e a commit-base errado (`f7dbeba`) nao abre nem fecha disputa;** o fato verdadeiro dentro dela se reproduz por conta propria (regra 31d).

Vira regra permanente: regra 32 do `FUSION-DESENHO-OFICIAL.md`.
