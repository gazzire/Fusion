# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas
1. **Invariante da Prova de Execução (Regras 4 e 9 do Desenho):** Quem constrói deve executar e provar localmente antes do empurrão, copiando a contagem de testes da saída do `unittest`, e não delegar a execução da suíte ao juiz/CI.
2. **Invariante da Concorrência e Determinismo de Estado (Regras 19 e 21 do Desenho):** Validação de formato de evidência deve ser à prova de falha, determinística e não disparar exceções não tratadas durante inspeção sintática ou de sistema de arquivos.
3. **Invariante da Verificação de Evidência por Máquina (Regra 19 e Desenho de Migração):** O formato `arquivo::simbolo#impressao` deve resolver inequivocamente símbolos qualificados (classes, métodos e funções) e ser imune a deslocamento superficial de linhas, sem introduzir falsos-positivos de ambiguidade.

---

### Objeções e Perguntas Duras

#### 1. Delegação da prova de execução local para o CI e ausência da contagem do unittest
- **Evidência:** `testes/test_migracao_evidencia.py:1`
- **Fraqueza da prova:** No resultado entregue, a Muse admite textualmente que *"A conferencia local dos testes que escrevem em arquivo temporario ficou limitada pelo ambiente de execucao desta sessao"* e transfere a execução completa dos 7 testes novos para o juiz do GitHub. Isso viola diretamente o Desenho (Passo 4 e Regra 9: *"a contagem de testes vem copiada da saida do unittest, nao de memoria"*). Teste em memória não substitui teste de integração dos arquivos temporários e do sistema de arquivos.
- **O que a reprodução do Claude deve testar:** Executar `testes/test_migracao_evidencia.py` em ambiente limpo, simulando restrições de permissão ou caminhos de temporários, e verificar se algum dos 7 testes quebra quando executado contra o disco real fora do mock em memória.

#### 2. Falso-positivo de ambiguidade em métodos homônimos de classes distintas
- **Evidência:** `prototipo/disputas.py:125`
- **Fraqueza da prova:** A entrega declara que *"simbolo repetido recusa por ambiguidade com as linhas listadas"*. Em bases orientadas a objetos e testes (como a própria suíte do FUSION), métodos com nomes idênticos (`test_executar`, `setUp`, `validar`) repetem-se constantemente em classes diferentes no mesmo arquivo. Se o resolvedor de símbolos busca apenas o identificador da função/método sem suportar qualificação de escopo (`Classe.metodo`), qualquer método homônimo tornará impossível a citação como evidência por falso alarme de ambiguidade.
- **O que a reprodução do Claude deve testar:** Criar um módulo contendo `class A: def run(self): pass` e `class B: def run(self): pass`. Submeter a evidência `modulo.py::run#hash` e `modulo.py::A.run#hash` ao `RegistroDisputas.abrir`. Provar que a primeira recusa sem instruir o escopo qualificado ou que a notação qualificada falha ao ser resolvida pelo extrator de AST.

#### 3. Fragilidade na validação do formato legado `arquivo:linha` contra linhas fora do arquivo ou vazias
- **Evidência:** `prototipo/biblioteca.py:414`
- **Fraqueza da prova:** A biblioteca e o registro de disputas passaram a exigir que o arquivo citado exista. Contudo, na aceitação do formato antigo `arquivo:linha`, a prova apresentada não demonstra o comportamento quando o arquivo existe, mas a linha fornecida é `<= 0`, maior que o número total de linhas (`EOF`), ou aponta para linha em branco/comentário.
- **O que a reprodução do Claude deve testar:** Chamar a validação de devolução em `Biblioteca` e abertura em `RegistroDisputas` passando `arquivo.py:99999` e `arquivo.py:0` com um arquivo real existente. Provar se o módulo lança exceção não tratada (`IndexError`, `ValueError`) ou se rejeita de forma controlada como erro de validação com o erro canônico correspondente (`ErroDisputa` / `ErroBiblioteca`).

#### 4. Sensibilidade do hash de impressão (`impressao`) a alterações cosméticas (espaçamento, comentários e docstrings)
- **Evidência:** `prototipo/disputas.py:125`
- **Fraqueza da prova:** A Muse afirma que *"a impressao tem que conferir com a arvore do simbolo"*. Não foi provado se o hash é gerado a partir do AST normalizado (sem nós de formatação) ou a partir do fatiamento do texto original do código fonte do nó. Se o cálculo for amarrado a fatias de texto bruto ou incluir docstrings/comentários de cabeçalho, qualquer correção ortográfica em comentário ou reformatação por ferramenta de estilo invalida a evidência retrospectivamente.
- **O que a reprodução do Claude deve testar:** Extrair a impressão de um símbolo válido, inserir um comentário inócuo (`# ajuste`) ou alterar aspas de docstring dentro do corpo do símbolo sem alterar nenhuma operação lógica (mesmo AST), e submeter a conferência. Verificar se a validação quebra acusando divergência de impressão.
