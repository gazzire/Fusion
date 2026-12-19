# Analise independente do Claude | rodada 013 (reapreciacao)

Limite de ancora declarado: `interpelacao-gemini-013.md` ja estava no ramo (commit 4da5dee) e eu li as cinco objecoes antes de reabrir o codigo; para reduzir o efeito, a lista abaixo parte do que o codigo e o git mostram, e nenhuma objecao numerada entra aqui.

## 1. O que mudou desde o meu ataque 012 (261496d)

- `git diff 261496d HEAD --numstat`: tres arquivos. `interpelacao-gemini-013.md` (novo), `tomada-rodada-012-corrigir-e23-a-e25.json` (novo: a executora `muse1` tomou o pacote as 08:18:50-03:00, sem entrega) e `resultado-muse-rodada-011.json` (63 linhas trocadas por reordenacao de chaves mais o campo `redisparo` do disparo da vigia, `c4a77bf`; conteudo de prova inalterado).
- Nada em `prototipo/`, `testes/`, `.github/` ou `FUSION-DESENHO-OFICIAL.md` mudou. `prototipo/biblioteca.py` e identico ao que ataquei na 012 (345 linhas lidas de novo hoje).
- Conclusao: **nao ha construcao nova**. E uma reapreciacao (mesmo precedente da apreciacao numero 10 em `estado.json`): nao soma nem zera rodada limpa, nao conta como rodada. O pacote `rodada-012-corrigir-e23-a-e25` segue valendo e ja esta em maos da executora.

## 2. O que a leitura do codigo mostra (sem objecao numerada)

1. E23 segue de pe no codigo: `prototipo/biblioteca.py:181` (`_ler_disco` dentro de `_base_para_escrita`) e `prototipo/biblioteca.py:163` (`_persistir`) sem trava entre eles. Dois processos reais que leem juntos concedem a mesma ficha duas vezes.
2. E24 segue: `prototipo/biblioteca.py:169` (`.tmp` de nome fixo) e `prototipo/biblioteca.py:170` (`open` cru). Alem do que registrei na 012, vejo uma consequencia que ainda nao medi: se uma escrita falha no meio de `json.dump` (`prototipo/biblioteca.py:171`) o `.tmp` parcial **nao e removido** (nao ha `try/finally`), e se dois escritores abrem o mesmo `.tmp` em `"w"`, o `os.replace` de um pode promover o arquivo ainda sendo escrito pelo outro. Hipotese: o arquivo definitivo pode ficar truncado, e dai todo `_ler_disco` levanta `ErroBiblioteca` ate alguem consertar a mao. A medir.
3. A leitura sozinha nao pega meio-arquivo: `os.replace` (`prototipo/biblioteca.py:172`) e atomico no POSIX e o leitor abre o arquivo definitivo (`prototipo/biblioteca.py:151`). Meio-arquivo so aparece por causa do `.tmp` compartilhado (item 2), nao por falta de trava de leitura.
4. Confinamento da evidencia: `_ARQUIVO_RE` (`prototipo/biblioteca.py:48`) aceita `.` e `/`, entao `../x:1` passa o formato; o corte vem depois, em `caminho.is_relative_to(self.raiz)` (`prototipo/biblioteca.py:278`), com `resolve()` antes (`:277`), que segue symlink. Ordem: confinamento antes de `is_file` (`:280`). Parece de pe; a medir com `..`, caminho absoluto e symlink para fora.
5. `_persistir` so troca a memoria depois do `os.replace` (`prototipo/biblioteca.py:173`); a copia de trabalho e `deepcopy` (`:183`). Falha de gravacao nao suja a memoria. Mas `_base_para_escrita` ja pos `self.dados = lido` (`:182`): isso e o disco lido, nao estado inventado.
6. Prova local: o ambiente desta rodada tem historico completo do git e a Sentinela fixada (untracked em `sentinela/`); a suite pode ser rodada num clone limpo para checar a afirmacao de "98 testes sem desculpa de ambiente".
7. E25 segue: `prototipo/biblioteca.py:325` e `prototipo/biblioteca.py:334` leem `self.dados`.

## 3. Hipoteses para o ataque 013

- M1: 50 processos reais emprestando a mesma ficha: mais de um `ok`, ou contagem de emprestimos abertos diferente de 1, ou excecao crua (E23, E24).
- M2: erro `ENOSPC` injetado em `open` e no meio de `json.dump`: memoria intacta? `.tmp` sobra? excecao crua?
- M3: leitores contra escritores reais em massa: `ErroBiblioteca` por JSON truncado, ou excecao crua; e a corrupcao do arquivo definitivo pelo `.tmp` compartilhado.
- M4: evidencia com `../`, caminho absoluto e symlink para fora da raiz: aceita antes de checar existencia?
- M5: clone limpo do HEAD: suite roda? quantos testes? dependencia de ambiente real?
- M6: citacao `arquivo:linha` valida: a objecao 5 cita `RESULTADO DA MUSE: limites_declarados` e `testes/test_biblioteca.py:69`; conferir o que a linha 69 de fato contem.
- M7: regressao: ataques 002 a 012 e a suite no estado atual.
