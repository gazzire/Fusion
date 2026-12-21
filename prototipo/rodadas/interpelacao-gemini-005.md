# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes tocadas

1. **Invariante de fallback e resiliência de modelos (Regra de Processo 11):** Falha transitória ou terminal em um modelo não pode abortar o ciclo sem testar a lista completa de candidatos, nem registrar ausência prematura.
2. **Invariante de não-vazamento de credenciais:** Nenhuma mensagem de erro de rede, URL de requisição ou rastreamento de pilha pode expor chaves (`GEMINI_API_KEY`) no disco ou nos artefatos de ausência.
3. **Invariante de determinismo temporal e ordenação:** Comparações de instantes entre fusos horários distintos e valores ingênuos (*naive* vs *aware*) não podem lançar exceção de tipo (`TypeError`) nem desordenar o histórico de rodadas.
4. **Invariante de integridade da suíte de testes (Regras de Processo 9 e 10):** A suíte versionada deve ser autossuficiente e determinística, sem depender de arquivos locais não rastreados para garantir cobertura total.

---

### Objeções e interpelações concretas

1. **Vazamento potencial de chave via `str(e)` na mensagem de ausência**
   - **Evidência:** `prototipo/interpelacao_gemini.py:58` e `prototipo/interpelacao_gemini.py:261`
   - **Interpelação:** A API do Gemini aceita a chave via parâmetro de consulta (`?key=...`) ou cabeçalho. Se a chamada falha com `HTTPError` ou `URLError` e a exceção é capturada em `prototipo/interpelacao_gemini.py:261` e repassada para `FalhaGemini` em `prototipo/interpelacao_gemini.py:58`, o texto da exceção carrega a URL completa com o segredo exposto? O código sanitiza explicitamente a string de erro antes de persistir a ausência no diário/arquivo?
   - **O que a reprodução deve testar:** Simular um erro HTTP 400/403 onde a URL da requisição contenha `?key=AIzaSy...` e verificar se a chave aparece em qualquer campo do arquivo de ausência gerado ou na mensagem de `FalhaGemini`.

2. **Truncamento da cadeia de fallback em erros 429/500/503 após retentativa**
   - **Evidência:** `prototipo/interpelacao_gemini.py:199` e `prototipo/interpelacao_gemini.py:226`
   - **Interpelação:** Muse afirma que erros transitórios (429, 500, 503) realizam uma retentativa no mesmo modelo. Se a retentativa falhar pela segunda vez, o loop em `prototipo/interpelacao_gemini.py:226` captura o erro e avança para o próximo modelo da lista, ou a exceção escapa e encerra a execução inteira? A Regra 11 exige que a cadeia esgote todos os candidatos viáveis antes de declarar ausência.
   - **O que a reprodução deve testar:** Configurar o transporte para responder 429 duas vezes no primeiro modelo (`gemini-2.5-flash`) e 200 no segundo candidato (`gemini-3.5-flash-lite`). O teste deve comprovar que o orquestrador não aborta na falha do primeiro e consome o segundo com sucesso.

3. **Incompatibilidade de fuso horário em instantes ingênuos (*offset-naive*)**
   - **Evidência:** `prototipo/interpelacao_gemini.py:123`
   - **Interpelação:** Muse afirma que `datetime.fromisoformat` trata "Z" e converte instantes sem fuso para UTC. Se o ISO vier sem indicação de fuso (ex: `"2026-12-18T18:05:00"`), `fromisoformat` retorna um objeto *offset-naive*. Se comparado diretamente com um objeto com fuso UTC (*offset-aware*), o Python lança `TypeError: can't compare offset-naive and offset-aware datetimes`. O código aplica `replace(tzinfo=timezone.utc)` de forma estrita em todos os caminhos?
   - **O que a reprodução deve testar:** Passar no mesmo lote um resultado com data contendo offset explícito (`-03:00`), um com `"Z"`, um sem fuso (`"2026-12-18T18:05:00"`) e um campo inválido, garantindo ordenação determinística sem levantar `TypeError`.

4. **Descompasso da suíte de testes entre ambiente local e repositório (Regra 9)**
   - **Evidência:** `testes/test_interpelacao_gemini.py:225` e declaração de teste no resultado da Muse ("Ran 30 tests, OK... A execucao local completa rodou 32 testes")
   - **Interpelação:** O commit no ramo traz 30 testes, mas a máquina de desenvolvimento executou 32 testes porque 2 dependem de configuração local não versionada. A integridade do julgamento determinístico da Sentinela exige que nenhum teste fique oculto ou condicionado a arquivos fora do controle de versão. Quais são esses 2 testes e por que eles não rodam no CI?
   - **O que a reprodução deve testar:** Rodar o comando do runner padrão (`python3 -m unittest discover -s testes`) em um ambiente limpo (sem variáveis ou arquivos locais de configuração) e validar se alguma asserção crítica de integração foi omitida da suíte versionada.

5. **Fragilidade da prova estática no teste de fluxo do GitHub Actions**
   - **Evidência:** `testes/test_interpelacao_gemini.py:225` e `.github/workflows/claude-ataca.yml:100`
   - **Interpelação:** A Muse cobriu o escape E2 apenas verificando a presença textual de `always()` no YAML através do teste unitário em `test_interpelacao_gemini.py:225`. Isso prova que a string existe no arquivo, mas não prova que a sintaxe do bloco de condições do GitHub Actions (`if: always() && ...`) avalia para verdadeiro quando a etapa anterior falha, nem se a proteção de branch aceita a saída desse step.
   - **O que a reprodução deve testar:** Avaliar a árvore sintática do YAML em conjunto com o contexto de expressões da action para provar se a condição composta não anula o `always()` caso o gatilho venha com status cancelado ou com falha de dependência upstream.
