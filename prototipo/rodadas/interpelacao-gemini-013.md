# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante da Prova Local e Confiabilidade da Execução (Regras 4 e 9 do Desenho):** Quem executa deve provar na fonte e reportar saídas reais de teste local. A terceirização do veredito para o CI do GitHub sem validação completa local fragiliza a cadeia de custódia da prova.
2. **Invariante de Imunidade Retroativa e Modo Duplo Estrito (Regras 1, 10 e 19 do Desenho):** O modo legado (`arquivo:linha`) deve preservar compatibilidade operacional sem forçar alterações casuísticas em suítes de ataque anteriores (007, 008, 009).
3. **Invariante de Delimitação de Árvore e Confinamento de Escopo (Regra de Fronteira e Regra 19):** Todo arquivo referenciado em disputas ou evidências deve ser resolvido e confinado à raiz do repositório sob auditoria.
4. **Invariante de Determinismo na Resolução de Símbolos:** O formato novo `arquivo::simbolo#impressao` deve ser capaz de distinguir métodos homônimos em escopos de classes distintas sem paralisar o sistema sob falso positivo de ambiguidade.

---

### Fragilidades da Prova e Objeções Concretas

#### 1. Terceirização da bateria de testes para o CI remoto e quebra da execução local
- **Evidência:** `testes/test_migracao_evidencia.py:1` e declaração de limite em `prototipo/rodadas/resultado-muse-*.json` (`"limites_declarados"`).
- **Fragilidade:** A Muse declara textualmente: *"A conferencia local dos testes que escrevem em arquivo temporario ficou limitada pelo ambiente de execucao desta sessao... e a bateria completa fica com o juiz do GitHub nesta entrega"*. Isso viola a Regra 9 ("a contagem de testes vem copiada da saida do unittest, nao de memoria") e a premissa de que a Muse constrói e prova localmente antes de empurrar. Se o ambiente local falhou ao lidar com arquivos temporários, não há prova conclusiva de que a suíte `test_migracao_evidencia.py` seja determinística ou livre de vazamento de estado.
- **O que a reprodução deve testar:** Claude deve isolar a execução de `testes/test_migracao_evidencia.py` sob ambiente com restrição estrita de descritores de arquivo ou diretório temporário isolado e verificar se a criação/destruição de arquivos temporários gera `PermissionError`, arquivos órfãos ou falha sob concorrência.

#### 2. Relaxamento casuístico do ataque histórico 009 para ocultar quebra de retrocompatibilidade
- **Evidência:** `prototipo/rodadas/rodada-009-claude-ataque.py:127` e `prototipo/disputas.py:138`.
- **Fragilidade:** Para contornar a falha no item G2 na execução 223, a Muse alterou o ataque anterior (`rodada-009-claude-ataque.py:127`) para "aceitar a quebra declarada da migração", porque a nova checagem de existência (`prototipo/disputas.py:138`) bloqueou preparações que usavam arquivos virtuais/isolados (`x.py`). Alterar o teste do juiz anterior para aprovar a entrega atual é mascaramento de regressão: a compatibilidade com o formato legado deveria tolerar raízes alternativas ou caminhos virtuais controlados em testes, em vez de exigir remendos nos ataques arquivados.
- **O que a reprodução deve testar:** Claude deve instanciar `prototipo/disputas.py` apontando para contextos sem arquivo no disco do processo (ou com caminho legado sob raiz parametrizada) para reproduzir se a validação rígida de `os.path.exists()` quebra chamadas legítimas em memória ou mocks usados pelo motor de testes.

#### 3. Paralisia por ambiguidade em métodos de classe com nomes idênticos
- **Evidência:** `prototipo/disputas.py:125` e `prototipo/biblioteca.py:414`.
- **Fragilidade:** Foi implementado que "simbolo repetido recusa por ambiguidade com as linhas listadas". Em bases orientadas a objetos, métodos como `__init__`, `validar`, `executar` ou `salvar` aparecem repetidamente em classes diferentes do mesmo arquivo. Se o analisador não aceita qualificação hierárquica (ex.: `Classe.metodo` ou `Classe::metodo`), qualquer tentativa de citar um método repetido em arquivo com múltiplas classes é sumariamente rejeitada por ambiguidade.
- **O que a reprodução deve testar:** Claude deve submeter ao validador de `prototipo/disputas.py` e `prototipo/biblioteca.py` uma citação de evidência apontando para um método `salvar` presente em duas classes do mesmo arquivo (`arquivo.py::ClasseA.salvar#hash`), verificando se o parser falha por não aceitar o ponto de qualificação ou se rejeita por colisão de nomes planos.

#### 4. Ausência de contenção de caminho (Path Traversal) na checagem de arquivo existente
- **Evidência:** `prototipo/disputas.py:125` em contraste com `prototipo/biblioteca.py:414`.
- **Fragilidade:** Na biblioteca, a documentação cita checagem de arquivo "dentro da arvore" (`prototipo/biblioteca.py:414`), enquanto no registro de disputas declara-se apenas que "o arquivo citado tem que existir" (`prototipo/disputas.py:125`). Se `disputas.py` aceita caminhos absolutos (ex.: `/etc/hosts` ou `C:\Windows\...`) ou sequências de escape (`../../fora_da_raiz`), um atacante ou rotina defeituosa pode forjar disputas válidas lastreadas em arquivos do sistema hospedeiro fora do controle de versão do repositório.
- **O que a reprodução deve testar:** Claude deve tentar abrir uma disputa em `prototipo/disputas.py` fornecendo caminhos com `../` ou caminho absoluto fora do repositório onde o arquivo exista no sistema operacional, verificando se a abertura é aceita em vez de rejeitada por violação de fronteira da árvore.
