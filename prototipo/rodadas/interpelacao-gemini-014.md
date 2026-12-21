# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas
- **Invariante de Correspondência de Tarefa e Portão de Rodada (Regras 9, 17 e 18 do Desenho):** O motor só pode aceitar e processar resultados cuja `tarefa` corresponda exatamente ao que está pendente em `tarefa_muse`. A entrega de quem executa deve responder ao pacote atribuído antes de permitir avanço do ciclo.
- **Invariante de Fechamento Obrigatório de Escapes (Regras 10, 15 e 16 do Desenho):** Uma rodada aberta por escapes confirmados (E26 a E30) exige correção ponta a ponta com reprodução executável de quebra prévia e passagem posterior.
- **Invariante de Validação Mecânica de Evidência (Regras 1, 2, 17 e 19 do Desenho):** Toda citação de evidência deve ser checada mecanicamente contra a árvore do commit (existência do arquivo, linha real e integridade estrutural), inclusive na coexistência transitória entre `arquivo:linha` e `arquivo::simbolo#impressao`.

---

### Objeções Técnicas

#### 1. Desvio total da tarefa cobrada pelo motor e ausência de reparo dos escapes E26 a E30
- **Evidência:** `prototipo/rodadas/resultado-muse-semente-fusion-bootstrap-001.json:1` (referenciada via `RESULTADO DA MUSE::tarefa#semente-fusion-bootstrap-001`) em contraste com `prototipo/estado.json::tarefa_muse#rodada-017-corrigir-e26-a-e30`.
- **Objeção:** O estado do motor estava cravado aguardando o pacote `rodada-017-corrigir-e26-a-e30` para sanar 5 escapes confirmados (E26 a E30). A Muse entregou uma tarefa completamente alheia (`semente-fusion-bootstrap-001`) sem alterar uma única linha de código do motor, das disputas ou dos coletores.
- **Onde a prova é fraca:** A entrega da Muse é absolutamente vazia quanto à tarefa atribuída. Não há teste de quebra, não há diff de correção e não há prova de regressão para nenhuma das falhas E26 a E30. Se o motor consumir esse JSON e avançar ou descartar a pendência, o portão de rodadas estará violado.
- **O que a reprodução deve testar:** Provar que, ao submeter esse `resultado-muse-*.json` com tarefa divergente de `tarefa_muse`:
  1. O motor rejeita o resultado como inválido ou não consome a entrega para fins de resolução da pendência;
  2. O estado permanece em `aguardando_correcao_muse` com os escapes E26 a E30 abertos;
  3. Nenhuma transição de rodada ocorre.

#### 2. Formato de evidência legado em arquivo não estruturado sem teste de contorno sintático
- **Evidência:** `prototipo/rodadas/semente-fusion-bootstrap-001.md:3`.
- **Objeção:** A Muse utilizou o formato de evidência legado `arquivo:linha` apontando para um documento Markdown (`prototipo/rodadas/semente-fusion-bootstrap-001.md:3`). Com a migração em andamento para o formato `arquivo::simbolo#impressao` (objeto dos escapes E27 a E30), o validador de evidência precisa lidar tanto com código que possui AST quanto com arquivos sem tabela de símbolos (markdown, json).
- **Onde a prova é fraca:** Não há demonstração de como o validador/coletor de evidências lida com arquivos textuais simples quando submetidos sob as novas regras de checagem estrita da árvore. Se o validador exigir símbolos cegamente em qualquer arquivo, quebrará arquivos `.md`; se tolerar `arquivo:linha` de forma frouxa, manterá aberta a brecha do escape E27 (aceitar linhas inexistentes ou fora da árvore).
- **O que a reprodução deve testar:**
  1. Testar o validador de evidência contra citações em arquivos que não contêm AST/símbolos (como `.md` e `.json`), assegurando que `arquivo:linha` valida a existência real do arquivo e da linha no commit sem disparar erro de parsing sintático de código;
  2. Testar que citações forjadas como `prototipo/rodadas/semente-fusion-bootstrap-001.md:99999` ou arquivos inexistentes falhem deterministicamente no validador;
  3. Testar a rejeição de tentativa de aplicar `arquivo.md::simbolo#impressao` em tipos de arquivo sem suporte a símbolos, exigindo erro claro de formato/tipo.

#### 3. Citação de construção sem alteração de lógica do sistema
- **Evidência:** `prototipo/rodadas/semente-fusion-bootstrap-001.md:3`.
- **Objeção:** A Muse declarou no vetor `construido` apenas um item apontando para a linha de uma semente markdown recém-criada, enquanto a infraestrutura básica do protótipo permanece retida pelos escapes E26 (`UnicodeEncodeError` crua em biblioteca), E28 (variação de impressão de símbolo no Python 3.12 vs 3.14) e E29 (três coletores divergentes).
- **Onde a prova é fraca:** Declarar "semente plantada para o crivo" como construção em `resultado-muse` não sana nenhuma das inconsistências dos coletores nem prova que o validador consegue conferir o diff da própria linha citada segundo a Regra 9 e a Regra 19.
- **O que a reprodução deve testar:** O Claude deve demonstrar via script executável que o diff atual contendo apenas o arquivo markdown não resolve os bugs de codificação e parsing já apontados no pacote `rodada-017`, mantendo os testes de E26 e E28 quebrados no ambiente de execução.
