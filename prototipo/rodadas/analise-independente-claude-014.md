# Analise independente do Claude | rodada 014 (reapreciacao)

Limite de ancora declarado: o texto atual de `interpelacao-gemini-013.md` (commit `85a15e4`, Gemini `gemini-flash-latest`) estava no ramo e eu o abri antes de ler o codigo. Para reduzir o efeito, a lista abaixo parte de `git` e do codigo; nenhuma objecao numerada entra nesta analise. Numero 014: o arquivo do Gemini foi **reescrito no lugar** (mesmo nome 013, outro modelo, cinco objecoes diferentes das que respondi em `rodada-013-claude.md`); nao sobrescrevo a minha resposta anterior, que fica como registro do texto antigo.

## 1. O que mudou desde o meu ultimo ataque (`c0af259`, reapreciacao 013)

- `git diff 261496d HEAD -- 'prototipo/*.py' testes .github`: **vazio**. `prototipo/biblioteca.py` (345 linhas), `prototipo/motor.py`, os testes e os fluxos estao identicos ao que ataquei na rodada 012. Nao ha construcao nova.
- Novidades de arquivo: o texto novo do Gemini (`85a15e4`); `tomada-rodada-012-corrigir-e23-a-e25.json` (a `muse1` tomou o pacote as 09:06-03:00 e segue construindo; nao existe `resultado-muse-rodada-012.json`); e o resultado mais recente da Muse, `resultado-muse-proposta-sala-limpa.json` (tipo `proposta_para_analise_do_ciclo`, "nao altera a construcao da rodada 012 em curso"), mais `proposta-sala-limpa.md`.
- Conclusao: reapreciacao, nao rodada. Nao soma nem zera rodada limpa. A proposta da sala limpa e pedido de analise do dono, tratada na secao 4.

## 2. Leitura do codigo (biblioteca)

1. **E23 de pe.** `prototipo/biblioteca.py:175` (`_base_para_escrita`, que chama `_ler_disco`) e `prototipo/biblioteca.py:163` (`_persistir`) sem trava entre a leitura e a gravacao. Duas instancias que leem juntas decidem sobre o mesmo disco. Tambem para **fichas distintas**: a segunda gravacao parte de uma copia sem o emprestimo da primeira e o apaga. Isso e perda de registro, nao so dupla concessao; ainda nao medi com fichas distintas.
2. **E24 de pe, mas a gravacao e por substituicao.** `prototipo/biblioteca.py:169` (`.tmp` de nome fixo) com `prototipo/biblioteca.py:170` (`open(tmp, "w")`) e `prototipo/biblioteca.py:172` (`os.replace`). O arquivo definitivo nunca e aberto para escrita: falha no meio nao o trunca. O que sobra e `.tmp` parcial e `OSError` crua.
3. **E25 de pe.** `prototipo/biblioteca.py:325` (`atrasos`) e `prototipo/biblioteca.py:334` (`escolher`) leem `self.dados` sem reler o disco.
4. **Conferencia de evidencia.** `prototipo/biblioteca.py:44` a `:51` (formato fechado ASCII, `\Z`), `prototipo/biblioteca.py:252` a `:290` (conferencia). Arquivo e linha: existencia e confinamento conferidos pela maquina. Comando: so o **formato** (`comando: X | saida: Y`, ambos nao vazios); a maquina nao reexecuta o comando, entao um comando forjado no formato passa. E o limite ja registrado na disputa 41. Barra vertical extra: o regex e guloso no `.*` da saida e preguicoso no comando, o primeiro `| saida:` separa; ainda a medir com variantes (espacos, tabulacao, quebra de linha, `|` no comando).
5. **Portao do motor.** `prototipo/motor.py:338` le `revisao.get("de_pe") is True`; `prototipo/motor.py:366` e o ramo do motivo. O `.get` vem depois de validacao de objeto na entrada (regras 17 e 18). A medir: `"true"`, `"True"`, `1`, `[]`, `None`, campo ausente, com diario gravado.
6. **Fluxo do juiz.** `.github/workflows/claude-ataca.yml:78` e `:79` trazem os ataques 010 e 011; o teste que prende a obrigatoriedade esta em `testes/test_interpelacao_gemini.py:613` e lista 002 a 011. O ataque 012 e o 013 ainda nao estao no fluxo: isso e a instrucao 5 do pacote em maos da Muse, nao falha nova.

## 3. Hipoteses para o ataque 014

- N1: 50 processos reais emprestando **fichas distintas** ao mesmo tempo: perda de registro no disco (E23) e excecao crua (E24); mais a mesma ficha, 3 repeticoes.
- N2: falha de escrita parcial no meio de `json.dump`, e morte do processo (`os._exit`) no meio: o arquivo definitivo continua JSON valido? memoria intacta? `.tmp` sobra?
- N3: evidencias de comando forjadas, vazias, com varias barras, quebra de linha, espacos; e as linhas `:325` e `:334` com leitor desatualizado (E25).
- N4: reconstituir o juiz do CI a partir do `.yml` atual (blocos `julgar`), confirmar 002 a 011 sem guarda, rodar a suite e os ataques 002 a 011, e conferir que `testes/test_interpelacao_gemini.py:613` esta verde.
- N5: `de_pe` com `"true"`, `1`, `[]`, `"True"`, `None`, ausente, contra `motor.rodar` real, com estado e diario conferidos.
- N6 (sala limpa): so analise de brechas do texto, sem reproducao executavel de falha de codigo, pois nao ha codigo.

## 4. Proposta da sala limpa (resultado mais recente da Muse)

Ha ideias boas e uma brecha de desenho que merece disputa propria. Vai para o registro como **estacionada**: a semente 001 e "criar todo o processo do FUSION e interligar as IAs", nao uma semente nascida de referencia; nenhuma das criterio-de-pronto cobre isso. Ela entra no desenho oficial so com consenso das tres vozes com reproducao, e nao ha reproducao possivel sem uma semente de referencia real. Detalhe na secao propria do resultado da rodada.
