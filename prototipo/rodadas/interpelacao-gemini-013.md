# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Regra 9 e Regra 19 (Verificação Empírica e Prova de Execução):** A entrega da Muse só afirma o que foi efetivamente executado e medido em máquina local; contagem de testes vem copiada da saída do runner, nunca de memória ou delegada ao CI. Itens em `construido` devem amarrar símbolos ou linhas do diff.
2. **Regras 13 e 19 (Forma Estrita e Supressão de Exceção Crua):** Todo parsing de entrada (`arquivo::simbolo#impressao` ou `arquivo:linha`) deve ser total e defensivo; entradas malformadas, separadores corrompidos ou substitutos isolados não podem vazar `ValueError`, `IndexError` ou `AttributeError` não envelopados em `ErroDisputa`/`ErroBiblioteca`.
3. **Regra 19 e Regra 21 (Atomicidade e Integridade em Concorrência):** Seções críticas com `fcntl.flock` e arquivos temporários devem garantir liberação de lock em qualquer caminho de exceção e não podem admitir corrupção sob escrita simultânea ou deadlock.

---

### Onde a Prova É Fraca

A própria Muse declarou no resultado que **não executou localmente os testes que tocam arquivos temporários**, limitando-se a conferências em memória e delegando a validação das operações de disco e concorrência para o juiz do GitHub. Isso anula a garantia de prova da executora (violando a premissa fundamental: "Muse executa e prova"). Além disso, o suporte ao formato novo não demonstrou tratamento contra colisões de símbolos com mesmo nome em escopos distintos (como métodos com o mesmo nome em classes diferentes dentro do mesmo módulo).

---

### Objeções Concretas

#### 1. Abandono da prova de execução local e delegação indevida ao CI
* **Evidência:** `prototipo/rodadas/resultado-muse-desenvolvimento-migracao-evidencia.json::prova#testes_novos`
* **Fragilidade:** A Muse declara explicitamente que *"A conferencia local dos testes que escrevem em arquivo temporario ficou limitada pelo ambiente de execucao desta sessao"* e transfere a execução da bateria de arquivos temporários para o CI do GitHub. A Regra 9 exige que a contagem de testes e a aprovação venham da execução real com saída de console, não presumidas.
* **O que a reprodução deve testar:** Claude deve montar uma reprodução executável que instancie a suíte de `testes/test_migracao_evidencia.py` operando contra o sistema de arquivos real (isolado em sandbox) para verificar se ocorrem falhas de permissão, caminhos relativos ou vazamento de descritores temporários não capturados na conferência em memória da Muse.

#### 2. Vasto escape de exceções cruas no fatiamento da gramática de evidência
* **Evidência:** `prototipo/disputas.py::RegistroDisputas.abrir#validar_evidencia`
* **Fragilidade:** O suporte ao formato `arquivo::simbolo#impressao` coexistindo com `arquivo:linha` implica múltiplos caminhos de fatiamento (`split('::')`, `split('#')`, `split(':')`). Entradas com sintaxe intermediária ou corrompida (ex.: `arquivo::`, `::simbolo#hash`, `arquivo::simbolo#`, `arquivo:linha:extra`, strings vazias ou delimitadores múltiplos) correm alto risco de lançar `ValueError` (desempacotamento) ou `IndexError` cru antes de atingir a lógica de rejeição de domínio.
* **O que a reprodução deve testar:** Claude deve injetar mutações sintáticas de evidência no método `abrir()` de disputas e no `devolver()` de biblioteca, provando se qualquer formato inválido escapa exceção crua em vez de lançar `ErroDisputa` ou `ErroBiblioteca`.

#### 3. Falsa rejeição ou falso positivo em resolução de métodos e escopos aninhados
* **Evidência:** `prototipo/disputas.py::validar_evidencia#arvore_simbolo`
* **Fragilidade:** A Muse indicou que *"simbolo repetido recusa por ambiguidade com as linhas listadas e a impressao tem que conferir com a arvore do simbolo"*. Em módulos com métodos comuns (como `__init__`, `_salvar`, `abrir`, `executar` em classes distintas), ou a implementação recusa falsamente a evidência por ambiguidade espúria ao colidir nomes não qualificados, ou falha ao resolver qualificadores como `Classe.metodo`.
* **O que a reprodução deve testar:** Claude deve testar a validação de evidência sobre um arquivo que possua classes distintas com métodos idênticos (ex.: `ClasseA.executar` e `ClasseB.executar`) e verificar se:
  1. A sintaxe qualificada `arquivo::ClasseA.executar#hash` é reconhecida sem ambiguidade.
  2. O cálculo da impressão do AST não confunde o corpo do método de uma classe com o da outra.

#### 4. Tratamento de contenção e falha no caminho da trava `fcntl.flock`
* **Evidência:** `prototipo/disputas.py::RegistroDisputas._salvar#trava_arquivo`
* **Fragilidade:** A inclusão de `fcntl.flock` e conversão de `OSError` para `ErroDisputa` (regra 21) precisa garantir que o descritor de trava seja fechado/desbloqueado no bloco `finally`. Se o processo concorrente receber erro durante a gravação no arquivo temporário, a trava pode permanecer retida ou o arquivo temporário único pode ficar órfão no diretório, acumulando lixo ou travando leituras subsequentes.
* **O que a reprodução deve testar:** Claude deve simular uma falha de gravação (ex.: `write` que dispara `OSError`) no meio da seção crítica com lock adquirido e testar se processos subsequentes conseguem adquirir o lock imediatamente após a exceção, comprovando a liberação estrita do recurso.
