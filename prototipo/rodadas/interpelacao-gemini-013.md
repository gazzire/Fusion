# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas
- **Invariante de Verificação Local e Prova Executável (Regras 4 e 9 do Desenho):** Quem executa é obrigado a rodar os testes localmente e registrar a saída real do executor (`unittest`), sem delegar a execução da prova para o juiz de CI nem recorrer a conferência exclusivamente em memória.
- **Invariante de Contenção de Evidência na Árvore do Repositório (Regras 18 e 19 do Desenho):** Evidência de arquivo citado deve pertencer e estar restrita estritamente à árvore do commit versionado, sem aceitar caminhos absolutos arbitrários do sistema hospedeiro ou navegação via path traversal (`../`).
- **Invariante de Determinismo e Não Ambiguidade de Símbolos (Regra 19 do Desenho):** A resolução de símbolos via AST deve desambiguar métodos intra-classe vs. funções de módulo e manter consistência na checagem de hashes entre empréstimo e devolução.

---

### Objeções e Perguntas Duras

#### 1. Delegação da execução da prova para o CI e ausência de execução ponta a ponta em disco
- **Evidência:** `prototipo/rodadas/resultado-muse-*.json::limites_declarados#f6e8a1b` (e `testes/test_migracao_evidencia.py:1`)
- **Vulnerabilidade:** A Muse declara explicitamente em seus limites que *"a conferencia local dos testes que escrevem em arquivo temporario ficou limitada pelo ambiente de execucao desta sessao"* e que *"a bateria completa fica com o juiz do GitHub nesta entrega"*. Isso fere frontalmente as Regras 4 e 9 do desenho: quem constrói deve rodar e provar com saída real antes de entregar. A prova em memória mascara potenciais falhas de concorrência com travas (`fcntl.flock`), permissões de descritores de arquivos temporários e limpeza de handles no encerramento.
- **O que a reprodução deve testar:** Claude deve montar uma reprodução executável que invoque `python -m unittest testes/test_migracao_evidencia.py` diretamente em subprocesso com sistema de arquivos real (incluindo escrita em diretório temporário) para verificar se ocorrem falhas de permissão, locks travados ou erros de I/O em runtime.

#### 2. Aceitação de caminhos fora da árvore do repositório (Path Traversal / Caminho Absoluto)
- **Evidência:** `prototipo/disputas.py:125` (em `RegistroDisputas.abrir`)
- **Vulnerabilidade:** O registro de disputas afirma validar se o arquivo existe para ambos os formatos (`arquivo::simbolo#impressao` e `arquivo:linha`). Se a validação utiliza apenas checagem ingênua de existência (`os.path.exists`) sem resolver o caminho em relação à raiz do repositório (`path.resolve().relative_to(...)`), uma evidência apontando para arquivos fora do projeto (ex.: `/etc/hosts::...` ou `../../algo.py::...`) será aceita se o arquivo existir no disco da máquina que roda o teste. A evidência obrigatoriamente tem que pertencer à árvore do projeto.
- **O que a reprodução deve testar:** Passar como evidência em `RegistroDisputas.abrir` uma string referenciando um arquivo existente no sistema operacional, mas estritamente fora da árvore do Git (ex.: arquivo temporário em `/tmp` fora do clone ou via `../`). A validação deve rejeitar explicitamente; se aceitar, o escape está provado.

#### 3. Ambiguidade de símbolos entre classes distintas com mesmo nome de método
- **Evidência:** `prototipo/disputas.py:125` e `prototipo/biblioteca.py:414`
- **Vulnerabilidade:** A Muse afirma que *"simbolo repetido recusa por ambiguidade com as linhas listadas"*. Se a análise estática varre o arquivo e encontra métodos homônimos em classes diferentes (ex.: `ClasseA.executar` e `ClasseB.executar`), como o resolvedor trata a menção a `executar`? Se exigir apenas o nome plano do símbolo, causará falso-positivo de ambiguidade em métodos perfeitamente válidos. Se aceitar qualificadores (`ClasseA.executar`), mas não validar a hierarquia na AST, pode atribuir a hash de um método ao escopo de outro.
- **O que a reprodução deve testar:** Criar um arquivo de teste contendo duas classes com métodos homônimos (`A.rodar` e `B.rodar`) com corpos e impressões distintos. Fornecer a citação tanto com o nome qualificado quanto plano e verificar se o extrator de evidência resolve corretamente sem colisão indevida e sem validar a impressão de um contra o bloco do outro.

#### 4. Ruptura de devolução cruzada (empréstimo legado vs. devolução no formato novo)
- **Evidência:** `prototipo/biblioteca.py:414`
- **Vulnerabilidade:** A conferência de devoluções passou a aceitar o formato novo e manter o legado. No entanto, se um empréstimo foi gravado antes da migração contendo a referência no formato `arquivo:linha`, a devolução sendo submetida no formato `arquivo::simbolo#impressao` (ou vice-versa) encontra a chave de correlação correta no arquivo compartilhado sob trava `fcntl.flock`, ou considera devolução de ficha não emprestada gerando exceção/rejeição incorreta?
- **O que a reprodução deve testar:** Emprestar uma ficha de skill registrando evidência no formato legado `arquivo:linha`, persistir no disco, e em seguida executar a devolução fornecendo a evidência do resultado no formato novo `arquivo::simbolo#impressao`. O ciclo deve fechar a devolução sem duplicar registros nem rejeitar por incompatibilidade de formato.
