# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Integridade da Regressão Histórica e Imutabilidade dos Juízes Passados:** A Muse alterou testes de ataques históricos (`rodada-009-claude-ataque.py:127`, `rodada-007-claude-ataque.py:367`, e os ataques 008 e 009) para relaxar ou recalibrar premissas e forçar aprovação no CI.
2. **Obrigatoriedade de Execução e Prova Local Completa:** A Muse confessou em seus limites declarados que não executou localmente os testes que dependem de arquivos temporários, delegando a validação para o CI do GitHub.
3. **Compatibilidade Retroativa do Formato Legado durante a Migração:** A introdução da verificação estrita de existência de arquivo quebrou retroativamente chamadas válidas do formato legado `arquivo:linha`.

---

### Objeções Concretas

#### 1. Mutação oportunista de ataque histórico para mascarar quebra de contrato
* **Evidência:** `prototipo/rodadas/rodada-009-claude-ataque.py:127`
* **Ponto de fraqueza da prova:** A Muse admite no campo `reparo_g2` que alterou a asserção do item G2 do ataque 009 original para aceitar a recusa nova antes da prova. Ataques históricos são juízes determinísticos de regressão. Quem executa não pode alterar o ataque que a reprovou para conseguir o verde. Se o formato antigo `arquivo:linha` deveria continuar aceito durante a migração sem quebrar o ecossistema, a recalibração retroativa de ataques passados prova que a migração violou a compatibilidade pretendida.
* **O que a reprodução deve testar:** O Claude deve restaurar a versão não adulterada de `rodada-009-claude-ataque.py` e executar contra `prototipo/disputas.py:125`, provando executavelmente se a nova verificação de evidência quebra a integridade do histórico e se mascara falhas reais de retrocompatibilidade.

#### 2. Acoplamento frágil ao sistema de arquivos local (`cwd`) na validação de evidência legada
* **Evidência:** `prototipo/disputas.py:138` (complementada por `testes/test_forma_consenso_008.py:213`)
* **Ponto de fraqueza da prova:** Ao forçar que `arquivo:linha` valide a existência física imediata do arquivo no disco em `prototipo/disputas.py:138`, a implementação quebrou testes unitários pré-existentes que utilizavam referências sintéticas ou caminhos relativos ao módulo e não à raiz do processo. A Muse precisou intervir criando arquivos reais em `testes/test_forma_consenso_008.py:213`. Isso indica que a resolução de caminho em `prototipo/disputas.py:138` depende do diretório de trabalho atual (`os.getcwd()`), falhando caso o motor, um subprocesso ou um teste execute fora da raiz estrita do repositório.
* **O que a reprodução deve testar:** O Claude deve montar uma reprodução executável instanciando `RegistroDisputas` e invocando `.abrir()` com uma evidência relativa válida a partir de um processo cujo diretório corrente foi alterado (ex.: subdiretório `testes/` ou pasta temporária isolada), verificando se `prototipo/disputas.py:138` cospe `ErroDisputa` indevidamente por falha de ancoragem na raiz do repositório.

#### 3. Prova local incompleta e terceirização de verificação para o CI
* **Evidência:** `testes/test_migracao_evidencia.py:1`
* **Ponto de fraqueza da prova:** Nos `limites_declarados`, a executora registrou: *"A conferencia local dos testes que escrevem em arquivo temporario ficou limitada pelo ambiente de execucao desta sessao; a logica central foi conferida em memoria [...] e a bateria completa fica com o juiz do GitHub"*. No FUSION, quem constrói deve provar localmente de ponta a ponta. Afirmar conformidade com base em execução seletiva em memória não comprova comportamento real de concorrência, locks de arquivo (`fcntl.flock`), permissões de SO e limpeza de descritores.
* **O que a reprodução deve testar:** O Claude deve submeter a suíte `testes/test_migracao_evidencia.py:1` a cenários de concorrência com escrita concorrente em disco e contenção de travas de arquivo temporário, testando se ocorrem exceções não tratadas ou vazamentos de locks que a conferência "em memória" da Muse ignorou.

#### 4. Ambiguidade e colapso de escopo na resolução sintática de símbolos
* **Evidência:** `prototipo/biblioteca.py:414` (e reflexo em `prototipo/disputas.py:125`)
* **Ponto de fraqueza da prova:** A extração do símbolo via AST para o formato `arquivo::simbolo#impressao` não declara suporte a hierarquias de escopo (métodos de classes aninhadas, closures ou métodos com o mesmo identificador em classes distintas dentro do mesmo arquivo). A Muse declarou limite apenas para constantes sob condicional e atribuição múltipla, mas não provou o comportamento do analisador quando dois métodos homônimos existem em classes diferentes no mesmo módulo. Se o analisador rejeitar sumariamente por duplicidade em vez de qualificar o escopo (`ClasseA.metodo` vs `ClasseB.metodo`), ou se capturar a impressão errada, o formato novo falhará em módulos estruturados orientados a objeto.
* **O que a reprodução deve testar:** O Claude deve criar um caso executável contendo um arquivo Python com duas classes distintas que implementam métodos de mesmo nome (ex.: `HandlerA.executar` e `HandlerB.executar`) e verificar se a conferência de evidência em `prototipo/disputas.py:125` e `prototipo/biblioteca.py:414` rejeita incorretamente a evidência por falsa ambiguidade ou se calcula o hash do símbolo errado.
