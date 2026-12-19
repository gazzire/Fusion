# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Regra 19 (Estado compartilhado, concorrência e integridade em disco):** Escrita atômica antes de alterar memória, recarga com controle de versão/trava obrigatória e validação estrita de evidências na árvore sem exceção crua.
2. **Regra 10 e Regra 15 (Prova executável ponta a ponta e integridade do CI):** Nenhuma entrega é aceita com prova puramente estática ou com testes quebrados no CI; ataques obrigatórios não podem ser omitidos da automação.
3. **Regra 18 (Tipagem estrita de campos de decisão):** Campos decisórios de veredito (`de_pe`, `concorda`) validados com `is True` e sem vazamento de tipo.

---

### Objeções Concretas

#### 1. Concorrência ilusória sem trava de arquivo ou versão atômica (E23)
* **Evidência:** `prototipo/biblioteca.py:175` e `testes/test_biblioteca.py:69`.
* **Fraqueza da prova:** A Muse afirma que recarregar o arquivo imediatamente antes de decidir e gravar resolve o problema de concorrência. Isso é uma premissa falsa de TOCTOU (*Time-of-Check to Time-of-Use*). Se duas instâncias executarem em paralelo, ambas recarregam o disco, leem a ficha como disponível, decidem emprestar e gravam sequencialmente: a segunda gravação sobrescreve a primeira sem que nenhuma perceba o conflito. O teste em `testes/test_biblioteca.py:69` é fraco porque roda chamadas puramente sequenciais (`muse1` termina antes de `muse2` ser chamada), não provando concorrência real entre processos.
* **O que a reprodução deve testar:** Claude deve montar uma reprodução multiprocesso executável (`multiprocessing` ou múltiplos subprocessos Python disparados em paralelo contra a mesma instância de arquivo) tentando emprestar a mesma ficha e fichas distintas concorrentemente em `prototipo/biblioteca.py:175`. A reprodução deve provar que ocorrem empréstimos duplicados da mesma ficha ou perda de registros no disco por falta de `fcntl.flock` ou controle atômico de versão (CAS).

#### 2. Gravação direta em disco sujeita a corrupção por falha de I/O (E24)
* **Evidência:** `prototipo/biblioteca.py:163` e `prototipo/biblioteca.py:169`.
* **Fraqueza da prova:** A Muse alega que manter o estado em uma cópia e só atualizar a memória após a gravação (`prototipo/biblioteca.py:163`) elimina divergência. Contudo, em `prototipo/biblioteca.py:169`, a abertura do arquivo de destino diretamente para escrita (ex.: `open(..., 'w')`) sem usar arquivo temporário com substituição atômica (`os.replace`) destrói o arquivo original se o processo cair ou a escrita falhar no meio. A memória pode até não mudar na instância local, mas o disco fica truncado ou com JSON inválido, violando a Regra 19 e corrompendo as instâncias seguintes. O teste em `testes/test_biblioteca.py:86` apenas simula falha lançada antes da abertura ou mock simples, sem testar a consistência do arquivo físico após falha no meio do fluxo de escrita.
* **O que a reprodução deve testar:** Claude deve injetar uma falha de gravação parcial durante o `write` em `prototipo/biblioteca.py:169` e verificar o estado do arquivo em disco. A prova deve demonstrar que leituras subsequentes levantam erro de decodificação de JSON porque o arquivo não foi preservado atomicamente.

#### 3. Validação frágil de comando e saída na conferência de evidências (E25)
* **Evidência:** `prototipo/biblioteca.py:252`, `prototipo/biblioteca.py:325` e `prototipo/biblioteca.py:334`.
* **Fraqueza da prova:** Em `prototipo/biblioteca.py:252`, a checagem de caminho e linha confere a árvore, mas o mecanismo de validação de comandos em `prototipo/biblioteca.py:325` e `:334` apoia-se em separador de texto (`comando | saída`). O validador aceita texto arbitrário como "saída registrada" sem confrontar se a execução de fato existiu no ambiente ou se é um comando inexistente/injetado com delimitadores forjados. Além disso, não há teste cobrindo a injeção de barras verticais extras ou caminhos contendo quebras de linha/espaços em branco.
* **O que a reprodução deve testar:** Claude deve submeter evidências de devolução com comandos forjados, saídas vazias com espaços em branco, ou cadeias com múltiplas barras verticais em `prototipo/biblioteca.py:325` e `:334`, demonstrando que a função valida como "acerto" uma evidência que não reflete execução real ou que aceita formatação inconsistente.

#### 4. Entrega com prova estática confessada e CI sabidamente vermelho
* **Evidência:** `resultado-muse-*.json` em `reparo_juiz_2` e `.github/workflows/claude-ataca.yml:78-79`.
* **Fraqueza da prova:** No registro `reparo_juiz_2`, a Muse admite textualmente que abandonou a execução determinística local ("a prova pos-reparo e estatica... porque a escrita de arquivos pelo Python foi recusada com PermissionError"). Não bastasse a ausência de execução local do juiz, a Muse admite nos limites declarados que o arquivo `.github/workflows/claude-ataca.yml` com as linhas 78 e 79 não subiu para o repositório remoto por erro 403, mantendo o teste `testes/test_interpelacao_gemini.py:613` deliberadamente vermelho. Entregar pacote sem execução completa e com fluxo do juiz sabidamente incompleto viola diretamente a Regra 10 e a Regra 15.
* **O que a reprodução deve testar:** Claude deve reproduzir a execução do CI com base na árvore remota atual e demonstrar que a falta das linhas 78-79 em `.github/workflows/claude-ataca.yml` faz o juiz pular a verificação obrigatória dos ataques 010 e 011, provando que o portão não pode ser considerado aprovado.

#### 5. Tratamento de tipos não estritos no portão de revisão final
* **Evidência:** `prototipo/motor.py:338` e `prototipo/motor.py:366`.
* **Fraqueza da prova:** A Muse afirma que `de_pe diferente de True bloqueia o portao sempre`. Contudo, em `prototipo/motor.py:338` e `prototipo/motor.py:366`, é necessário confirmar se entradas contendo tipos anômalos (como listas, strings `"True"`, ou inteiros `1`) são filtradas estritamente com `is True` antes de qualquer outra ramificação lógica, ou se desencadeiam exceções não tratadas no motor que impedem a gravação do motivo no diário.
* **O que a reprodução deve testar:** Claude deve submeter cargas com `de_pe="true"`, `de_pe=1` e `de_pe=[]` diretamente contra o motor em `prototipo/motor.py:338` e provar se há escape de tipo ou falha de registro de parada no diário.
