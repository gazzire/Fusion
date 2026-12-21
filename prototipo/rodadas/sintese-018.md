# Sintese da rodada 018 (rodada 14 do contador)

## O que a divergencia ensinou

1. **Reverter nao e voltar a base julgada.** O revert da construcao 017 desfez o ultimo commit da Muse (`31af180`) e deixou o anterior (`bb61916`), que nunca foi atacado. O ramo ficou com suite vermelha (53 falhas contra 184 OK), 13 e 18 testes removidos, `motor.py` sem funcoes, `flock` sumido e modulos que so importam com a raiz no caminho. A conferencia que faltou e simples e de maquina: o hash de cada arquivo contra a ultima base julgada.
2. **"Os testes atuais sao o juiz" so vale se os atuais forem os julgados.** O pacote 018 herdou testes enfraquecidos por uma tentativa anterior. O chao tem que ser restaurado antes de qualquer correcao, e a contagem de testes por arquivo e piso (regra 18).
3. **Fechar E26 e E27 por reescrita custa mais do que o escape.** O HEAD captura `UnicodeError` e recusa fora da arvore, mas perdeu trava, assinatura e a propriedade que as regras 19, 21 e 22 provaram. Correcao e mudanca minima no simbolo nomeado, nao reescrita.
4. **Portao por nome de arquivo nao e portao por tarefa.** `kernel/watchdog.py::pacote_pendente` e `prototipo/executora_github.py::gravar_resultado_e_registrar` nunca leem nem fixam `tarefa` no conteudo (E36).
5. **Objecoes do Gemini (014):** O1 certa na propriedade e errada nos fatos (caminhos inexistentes, resultado de 19/12 e nao entrega 017); O2 e O3 nao se confirmam. A regra 22 de novo: conferir a objecao pelo que o arquivo contem.

## Regra permanente

Regra 26 do `FUSION-DESENHO-OFICIAL.md`: reversao devolve a ultima arvore atacada e julgada, conferida por hash e por suite verde antes de qualquer correcao; contagem de testes por arquivo e piso; `tarefa` do resultado conferida por quem grava e por quem fecha a pendencia.

## Estacionado e aberto

Disputas 49 a 53 (E26 a E30) e 56 a 60 (E32 a E36) abertas; 61 fechada; 62 estacionada (mensagem de recusa de `.md::simbolo#impressao`). 54 (E31) segue como em `sintese-017.md`. Fora do escopo: aposentar o formato `arquivo:linha`, migrar as citacoes dos ataques, Porteiro e executora do GitHub alem da conferencia de `tarefa`.
