# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Atomicidade da entrega da Muse e proteção contra perda de estado / repetição de chamada** (Desenho: *Cuidados obrigatórios do ciclo* e *Regra 17*).
2. **Imutabilidade dos ataques anteriores e juiz determinístico sem atalhos** (Desenho: *Regra de fronteira*, *Regra 10* e *Regra 15*).
3. **Consistência lógica e validação estrita do consenso** (Desenho: *Regra 17*).
4. **Tratamento de falha que não quebra no próprio tratamento** (Desenho: *Regra 12* e *Regra 14*).
5. **Conferência mecânica de citação contra o diff da entrega** (Desenho: *Regra 9* e *Regra 17*).

---

### Objeções e Fragilidades da Prova

#### 1. Remoção prematura do resultado antes do diário abre janela de perda irrecuperável de entrega
- **Evidência:** `prototipo/adaptadores/muse_estado.py:68` e `prototipo/motor.py:348`.
- **Fragilidade:** Em `prototipo/adaptadores/muse_estado.py:68`, o arquivo de resultado da Muse é excluído imediatamente após validar que o conteúdo lido é um objeto JSON válido, mas **antes** de o motor registrar a etapa no diário em `prototipo/motor.py:348` (e `prototipo/diario.py:143`). Se o processo sofrer interrupção (crash, `SIGKILL`, falha de I/O ou exceção no salvamento do diário) entre a exclusão e o registro, o arquivo foi destruído e o diário ficou sem a entrada. Na retomada, o ciclo trava ou reexecuta sem o histórico da rodada, violando a garantia de que entrega validada não é perdida nem repete chamada.
- **O que a reprodução do Claude deve testar:** Injetar uma falha de gravação ou simular encerramento abrupto em `prototipo/motor.py:348` logo após o retorno de `muse_estado.pedir()`. Provar executavelmente que o arquivo `resultado-muse-*.json` sumiu do disco sem deixar rastro no `diario.json`, impedindo qualquer retomada segura.

#### 2. Adulteração ou contorno do ataque 008 intacto mascara quebra no CI
- **Evidência:** `resultado-muse-rodada-008` (campo `"reparo_q8"`), `limites_declarados` da Muse e `.github/workflows/claude-ataca.yml:76`.
- **Fragilidade:** A Muse declara que o ataque 008 falha com código de saída 1 devido à asserção rígida de 51 testes no item Q8, mas ao mesmo tempo introduz uma chave `"reparo_q8"` datada de `2026-12-19T00:20:00-03:00` ("reparo reprova encolhimento"). Se o arquivo de ataque da rodada 008 foi editado sem passar pelo processo de revisão do Claude, violou-se a imutabilidade das reproduções. Se o arquivo não foi alterado, o passo em `.github/workflows/claude-ataca.yml:76` encerra com código 1, tornando falso o julgamento de rodada pronta. A prova apresentada pela Muse é fraca porque assume código 1 como "esperado e irrelevante" por divergência de premissa.
- **O que a reprodução do Claude deve testar:** Executar o script original de ataque da rodada 008 exatamente no estado em que foi submetido pelo Claude no commit original e verificar o código de retorno. Se sair com 1, o CI está quebrado e a rodada não pode ser considerada fechada nem apta a seguir sem revalidação do juiz.

#### 3. Portão cego a divergência textual contraditória quando `concorda is True`
- **Evidência:** `prototipo/adaptadores/base.py:82` e `prototipo/motor.py:298`.
- **Fragilidade:** Em `prototipo/adaptadores/base.py:82`, a função `forma_consenso` normaliza qualquer valor não booleano `True` para `False`. Porém, se a resposta contiver `{"concorda": True, "divergencia": "Há erro crítico de lógica pendente"}`, o adaptador preserva o dicionário e o motor em `prototipo/motor.py:298` verifica exclusivamente `concorda is True`. O portão abre `pronto_para_o_dono` ignorando uma contradição flagrante onde a IA sinaliza divergência textual real mas preenche o campo booleano como verdadeiro.
- **O que a reprodução do Claude deve testar:** Alimentar o motor com consenso de adaptador simulado trazendo `concorda=True` e `divergencia="falha grave"`. Demonstrar que o motor em `prototipo/motor.py:298` avança para encerramento sem alertar sobre o dissenso explícito no payload.

#### 4. Tratamento de erro na gravação atômica vulnerável a descritores abertos e `os.replace`
- **Evidência:** `prototipo/disputas.py:86` e `prototipo/disputas.py:103`.
- **Fragilidade:** Em `prototipo/disputas.py:86`, a persistência atômica escreve em arquivo temporário antes de aplicar `os.replace` em `prototipo/disputas.py:103`. O teste de falha simula erro genérico, mas não testa a liberação de lock/descritor de arquivo antes do `os.replace` ou da tentativa de `os.remove` no bloco `except`. Se o `fsync` ou a troca levantar uma exceção de sistema de arquivos (comum em volumes montados de CI ou sistemas com lock de processo concorrente), o `os.remove` no `except` pode disparar um novo `PermissionError`/`OSError`, violando a Regra 12 de que todo o caminho de falha deve ser blindado contra falhas internas.
- **O que a reprodução do Claude deve testar:** Simular falha de I/O durante o `os.replace` mantendo o arquivo temporário com bloqueio aberto, aferindo se `_salvar` em `prototipo/disputas.py:103` lança exceção não tratada originada dentro do próprio bloco de limpeza `except`.

#### 5. Validador de citações não confere presença no diff do commit
- **Evidência:** `testes/test_forma_consenso_008.py:246` e `prototipo/configuracao.py:60`.
- **Fragilidade:** O teste `testes/test_forma_consenso_008.py:246` apenas verifica se os caminhos citados no resultado existem na árvore de arquivos e se a linha indicada está dentro do arquivo. Isso não atende à Regra 9 do desenho ("cada item de construído cita arquivo:linha presente no diff"). A citação `prototipo/configuracao.py:60` foi aceita pelo teste meramente porque o arquivo existe fisicamente, e não porque aquela linha foi de fato modificada ou entregue na rodada atual. A prova permite que a Muse continue citando arquivos estáticos antigos sem que a automação detecte que o diff não tocou a linha referenciada.
- **O que a reprodução do Claude deve testar:** Criar um `resultado-muse.json` de teste contendo citação de `arquivo:linha` de um arquivo versionado arbitrário que não foi tocado no diff da rodada e verificar se `testes/test_forma_consenso_008.py:246` aceita a citação como válida (falso-positivo da asserção).
