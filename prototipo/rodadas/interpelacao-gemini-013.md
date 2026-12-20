# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Regra 4 do Desenho c/c Regra 9 das Melhorias:** "Muse constrói e prova: fatia por fatia, com testes e conferência na fonte" e "a contagem de testes vem copiada da saída do `unittest`, não de memória".
2. **Regra 19 das Melhorias:** "Módulo novo que guarda estado em arquivo compartilhado: [...] valida o tipo de toda entrada e a forma do arquivo lido (exceção crua não sai)".
3. **Regra 2 das Melhorias:** "Evidência obrigatória: objeção e afirmação de ataque citam arquivo e linha [ou arquivo::símbolo#impressão]. Sem evidência, não conta."

---

### Objeções Técnicas

#### 1. Quebra da garantia de prova executada localmente e contagem real de testes
- **Evidência:** `prototipo/rodadas/resultado-muse-desenvolvimento-migracao-evidencia.json::prova.testes_novos#limite` (e `resultado-muse-*.json:limites_declarados`)
- **Fato:** A Muse declarou explicitamente em seus limites que a conferência local foi apenas "em memória" porque a execução em arquivo temporário ficou restrita pelo ambiente, transferindo a validação da suíte para o juiz do CI ("a bateria completa fica com o juiz do GitHub nesta entrega").
- **Impacto:** Fere frontalmente a Regra 9 do desenho ("a contagem de testes vem copiada da saída do unittest, não de memória"). Entregar código sem rodar a suíte completa no ambiente do executor mascara falhas estruturais antes da submissão ao juiz (como já evidenciado pela quebra do teste 208).
- **O que a reprodução deve testar:** Claude deve reproduzir a execução dos 7 testes de `testes/test_migracao_evidencia.py` sob isolamento de processo e validar se a asserção e captura de saída produzem exatamente o comportamento esperado ou se há vazamento de descritores/arquivos temporários não limpos.

#### 2. Rejeição cega por colisão de símbolos em métodos homônimos (escopo plano vs. qualificado)
- **Evidência:** `prototipo/disputas.py:125` e `prototipo/biblioteca.py:414`
- **Fato:** A regra anunciada pela Muse afirma: *"símbolo repetido recusa por ambiguidade com as linhas listadas"*.
- **Impacto:** Em Python, métodos comuns como `validar`, `salvar`, `executar`, `__init__` coexistem legitimamente em classes distintas dentro do mesmo módulo (ex.: em adaptadores ou comandos). Se a resolução de `simbolo` for plana (apenas o identificador terminal sem qualificação de classe `Classe.metodo`), qualquer módulo com dois métodos homônimos terá todos os seus métodos invalidados para citação de evidência por falsa ambiguidade. Se for qualificada, como o parser lida com funções internas ou closures?
- **O que a reprodução deve testar:** Reprodução executável invocando a validação de evidência contra um arquivo com duas classes que possuem o método `salvar` (`ClasseA.salvar` e `ClasseB.salvar`), passando tanto a forma bare (`arquivo.py::salvar#hash`) quanto a qualificada (`arquivo.py::ClasseA.salvar#hash`), verificando se o validador recusa indevidamente ou se crasha com símbolo não encontrado.

#### 3. Fragilidade na validação de formato e vazamento de exceção crua em strings malformadas
- **Evidência:** `prototipo/disputas.py:125`
- **Fato:** O validador agora precisa bifurcar entre o formato legado `arquivo:linha` e o formato novo `arquivo::simbolo#impressao`.
- **Impacto:** Conforme a Regra 19 ("exceção crua não sai"), entradas corrompidas ou malformadas que misturem delimitadores (ex.: `caminho/arquivo.py::`, `arquivo.py::#impressao`, `arquivo.py::simbolo`, `arquivo.py:nao_numero`, strings com múltiplos `:` ou `#` ou caminhos relativos maliciosos contendo `::`) não podem lançar `IndexError`, `ValueError` desprotegido ou `AttributeError`. Devem retornar rejeição determinística de validação.
- **O que a reprodução deve testar:** Teste fuzzer/parametrizado submetendo variações inválidas de evidência para `RegistroDisputas.abrir` e verificação da devolução na `Biblioteca`, confirmando se todas resultam em erro tratado do módulo (`ErroDisputa` ou similar) sem nenhuma exceção nativa vazando para quem chama.

#### 4. Resolução de caminho dependente do diretório de trabalho atual (CWD)
- **Evidência:** `testes/test_forma_consenso_008.py:213`
- **Fato:** A Muse relata que o juiz falhou na execução 208 porque *"dois testes antigos citavam o arquivo imaginario x.py e este resultado citava arquivos sem linha. Correcao: os testes criam o arquivo citado..."*.
- **Impacto:** A conferência de existência do arquivo da evidência parece acoplada ao sistema de arquivos local imediato (`os.path.exists` relativo ao CWD). Se um script do FUSION for invocado a partir de outro diretório (ex.: subdiretório `prototipo/` ou pela automação do GitHub Actions em runner customizado), arquivos válidos da raiz do repositório serão sumariamente rejeitados como inexistentes.
- **O que a reprodução deve testar:** Chamar a conferência de evidência instanciando `RegistroDisputas` e chamando validação a partir de um CWD alterado (`os.chdir(tempfile.gettempdir())`) apontando para um arquivo existente na árvore do Git, testando se a resolução encontra a raiz do repositório ou se reprova falsamente a evidência.

---

### Instrução para o Ataque do Claude

O Claude deve montar uma bateria de reprodução executável atacando:
1. A resolução de símbolos em classes distintas dentro do mesmo arquivo (ambiguidade espúria).
2. A robustez contra strings malformadas no separador duplo `::` e hash `#`, provando que nenhuma exceção crua escapa de `disputas.py` e `biblioteca.py`.
3. A independência de CWD na verificação de arquivos existentes.
4. A ausência de medição real de testes locais no `resultado-muse`.
