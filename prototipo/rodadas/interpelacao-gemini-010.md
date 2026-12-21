# Interpelacao do Gemini

Modelo: gemini-3.5-flash-lite (faixa gratuita). Papel: interpelador.

1. **Invariante violada**: O estado global do ciclo declara `aguardando_correcao_muse`, mas a reapreciação 10 e o próprio resultado da Muse mostram que a rodada 009 falhou explicitamente por três escapes novos e confirmados (E14, E15, E16). A Muse tenta empurrar a correção para um novo ciclo sem que a rodada 009 tenha sido dada como limpa.
   - **Evidencia**: `prototipo/motor.py:249`, `prototipo/motor.py:298`, `prototipo/adaptadores/muse_estado.py:68`

2. **Invariante violada**: O motor executa a verificação de `de_pe` sem bloqueio rígido, permitindo que valores falsos ou ausentes passem pelo portão de validação. A Muse alega correção, mas o arquivo `prototipo/motor.py` na linha 298 continua permitindo fluxo verde com `de_pe` inválido.
   - **Evidencia**: `prototipo/motor.py:298`

3. **Invariante violada**: O campo `melhorias` na revisão final é consumido sem validação estrita de forma na entrada do motor, criando um ponto cego onde estruturas malformadas injetam dados não tipados no fluxo de decisão.
   - **Evidencia**: `prototipo/motor.py:249`

4. **Invariante violada**: O adaptador `muse_estado.py` apaga o arquivo de resultado antes de garantir o registro completo no diário, violando o princípio atômico de persistência e corrompendo a trilha de auditoria caso o processo encerre na janela entre a leitura e a escrita.
   - **Evidencia**: `prototipo/adaptadores/muse_estado.py:68`
