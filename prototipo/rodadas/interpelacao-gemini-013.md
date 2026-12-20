# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

Interpelação da construção recente da Muse (migração para formato de evidência estruturada `arquivo::simbolo#impressao`, modo duplo no registro de disputas e na biblioteca).

---

### Invariantes tocadas
- **Regra de papel ("Muse executa e prova")**: a executora não pode transferir a responsabilidade da prova para o CI sob alegação de restrição de ambiente local.
- **Regra 13 ("Nunca sai com exceção crua") e Regra 19 ("Módulo novo que guarda estado")**: funções que analisam arquivos para extração de símbolos e impressões não podem explodir com exceções não tratadas (`SyntaxError`, `UnicodeDecodeError`, etc.).
- **Regras 18 e 19 (Conferência estrita de existência de arquivo e linha por máquina)**: tolerância ao modo legado `arquivo:linha` não pode abrir brecha para linhas fora dos limites do arquivo real.
- **Robustez e completude do formato de evidência (Melhorias 1 e 2)**: o formato de símbolo deve ser unívoco sem inviabilizar símbolos legítimos homônimos em escopos distintos (classes/módulos).

---

### Objeções concretas

#### 1. Prova omitida localmente e delegação de execução ao CI
- **Evidência**: `testes/test_migracao_evidencia.py:1`
- **Onde a prova é fraca**: No resultado entregue, a Muse admite explicitamente no limite declarado que a conferência de testes que escrevem temporários não foi executada na sessão local e foi delegada para o juiz do GitHub. Isso quebra o papel mandatório da Muse ("quem constrói, prova localmente") e deixa sem validação imediata a interação entre os arquivos temporários da migração e a trava `fcntl.flock` introduzida para mitigar os escapes E23 a E25.
- **O que a reprodução do Claude deve testar**: Executar a suíte `testes/test_migracao_evidencia.py` sob as mesmas condições restritas de permissão e concorrência para verificar se operações de arquivo temporário falham, deixam travas presas ou geram arquivos órfãos sem captura de `OSError`.

#### 2. Risco de escape de `SyntaxError` e `UnicodeDecodeError` ao inspecionar arquivos não-Python ou corrompidos
- **Evidência**: `prototipo/disputas.py:125`
- **Onde a prova é fraca**: A resolução do símbolo e o cálculo de `#impressao` exigem parsing sintático do arquivo apontado. A entrega cita alterações em arquivos que não são módulos Python estruturados (ex.: `.github/workflows/claude-ataca.yml:172` e arquivos `.md` / `.json`). Se uma evidência apontar para um arquivo não-Python ou para um `.py` com sintaxe quebrada ou codificação não-UTF8, a extração de AST pode disparar exceção crua (`SyntaxError`, `UnicodeDecodeError`, `tokenize.TokenError`). Pela regra 19, exceção crua não pode vazar de `disputas.py` nem de `biblioteca.py`.
- **O que a reprodução do Claude deve testar**: Chamar a validação de evidência em `RegistroDisputas.abrir` e `Biblioteca.devolver` passando:
  1. Arquivo não-Python existente com sintaxe arbitrária (`.yml`, `.json`, `.md`) sob o formato `arquivo::simbolo#impressao`;
  2. Arquivo `.py` sintaticamente inválido.
  Verificar se o código levanta `SyntaxError`/exceção não encapsulada em vez de recusar a evidência de forma determinística via `ErroDisputa` ou retorno controlado.

#### 3. Ambiguidade espúria e colisão de métodos homônimos entre classes
- **Evidência**: `prototipo/biblioteca.py:414`
- **Onde a prova é fraca**: A Muse declara que "símbolo repetido recusa por ambiguidade com as linhas listadas". Em bases de código orientadas a objetos, métodos como `__init__`, `executar`, `validar` ou `salvar` aparecem repetidamente em classes distintas dentro do mesmo módulo. Se o coletor de símbolos opera de forma plana sem qualificação de classe (`Classe.metodo`), qualquer método homônimo comum em classes diferentes se torna impossível de ser citado, gerando falso positivo de ambiguidade. Se opera com escopo, como lida com funções internas ou closures?
- **O que a reprodução do Claude deve testar**: Submeter ao analisador de evidências um arquivo que contenha duas classes com um método de mesmo nome (ex.: `ClasseA.validar` e `ClasseB.validar`). Tentar citar `validar` e `ClasseA.validar`, verificando se o resolvedor recusa erroneamente a citação qualificada ou se bloqueia toda e qualquer citação do método por ambiguidade incontornável.

#### 4. Brecha no modo de migração legado `arquivo:linha` contra número de linha inexistente
- **Evidência**: `testes/test_forma_consenso_008.py:213`
- **Onde a prova é fraca**: Para resolver a quebra de testes antigos, a Muse passou a exigir apenas que o arquivo exista em disco. No entanto, a regra 19 determina que arquivo e linha devem existir na árvore. Não há prova nos testes de que o modo legado valide se a linha citada é positiva e inferior ou igual ao total de linhas do arquivo. Se aceitar `arquivo.py:999999` apenas checando `os.path.exists(arquivo)`, a garantia de que a linha existe foi relaxada indevidamente.
- **O que a reprodução do Claude deve testar**: Tentar registrar disputa ou devolver ficha de biblioteca usando o formato legado com arquivo existente e número de linha fora dos limites (ex.: linha `0`, linha negativa `-5`, ou linha `999999` em arquivo de 50 linhas). O validador deve recusar explicitamente a evidência em vez de aprová-la apenas pela existência do arquivo.
