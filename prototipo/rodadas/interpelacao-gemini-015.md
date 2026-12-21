# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes tocadas
1. **Invariante de alinhamento de tarefa e ciclo fechado (Regra 2 do Ciclo e Regra 18 do Desenho):** O resultado entregue pela executora deve obrigatoriamente responder ao pacote despachado e registrado no estado (`tarefa_muse`). Desvios arbitrários de tarefa quebram o sequenciamento determinístico.
2. **Invariante de comprovação empírica e integridade de entrega (Regra 9 e Regra 10 do Desenho):** Todo resultado de execução que altera o repositório deve comprovar a suíte de testes com saída copiada do `unittest` e demonstrar a correção dos escapes apontados antes de declarar avanço.
3. **Invariante de higidez da base de código (Escapes E26 a E36):** Nenhuma transição de semente ou avanço de fase pode ocorrer sobre uma árvore com suíte quebrada, regressões não atacadas ou remoção indevida de travas de concorrência (`flock`) e motor.

---

### Objeções concretas

1. **Desvio de tarefa e desacoplamento do estado oficial**
   - **Evidência:** `RESULTADO_MUSE::tarefa#semente-fusion-bootstrap-001` em confronto com `ESTADO::tarefa_muse#rodada-019-restaurar-base-e-corrigir-e26-a-e30`.
   - **Objeção:** O pacote de trabalho designado à Muse no estado era categoricamente `rodada-019-restaurar-base-e-corrigir-e26-a-e30` (passo mandatório: restaurar a base `0e38263` e fechar os escapes E26 a E30). A Muse entregou um resultado apontando para a tarefa `semente-fusion-bootstrap-001`, ignorando solenemente o pacote atribuído. Como o motor e o orquestrador aceitariam validar ou processar uma entrega cuja chave de tarefa destoa daquela registrada no diário/estado pendente?
   - **O que a reprodução deve testar:** Claude deve montar teste executável onde o orquestrador rejeita categoricamente qualquer arquivo `resultado-muse-*.json` cujo campo `tarefa` não coincida estritamente com `estado["tarefa_muse"]`, impedindo avanço de rodada ou marcação de sucesso sob tarefa fantasma.

2. **Omissão total de comprovação de testes e violação da Regra 9 do Desenho**
   - **Evidência:** `RESULTADO_MUSE::construido#prototipo/rodadas/semente-fusion-bootstrap-001.md:3` confrontado com `DESENHO::Melhorias de processo#9`.
   - **Objeção:** A Regra 9 determina taxativamente: *"a contagem de testes vem copiada da saida do unittest, nao de memoria"*. O payload entregue pela Muse sequer possui o campo de contagem de testes ou evidência de execução da suíte. A entrega limita-se a um arquivo markdown de semente, omitindo os testes obrigatórios que provariam se a árvore sequer roda sob `python3 -I`. Entregar commit sem métrica de testes executados é prova nula.
   - **O que a reprodução deve testar:** Script que valida a estrutura do JSON de resultado da Muse, falhando imediatamente a validação se a chave com contagem e extrato de saída do `unittest` estiver ausente, vazia ou descolada da execução real no branch.

3. **Inércia operacional sobre árvore sabidamente corrompida (E32 a E36 e E26 a E30 em aberto)**
   - **Evidência:** `ESTADO::motivo_parada#rodada-14-documentos-numerados-018` e `RESULTADO_MUSE::construido#prototipo/rodadas/semente-fusion-bootstrap-001.md:3`.
   - **Objeção:** O estado registra expressamente que a base ativa herdou a tentativa `bb61916` (suíte vermelha, funções do motor arrancadas, `flock` removido, quebra sob `-I`). O ato de plantar um arquivo `.md` não restaura `0e38263` nem fecha nenhum dos escapes E26 a E30 ou E32 a E36. Tratar o plantio de semente como feito concluído enquanto a infraestrutura do motor está em colapso mascara o estado crítico de quebra.
   - **O que a reprodução deve testar:** Reproduzir em shell a verificação da árvore após o commit da Muse: executar `python3 -I -m unittest` e verificar se a suíte falha ou se imports críticos do motor quebram, provando de forma automatizada que a entrega da Muse não sanou a base quebrada registrada em `motivo_parada`.
