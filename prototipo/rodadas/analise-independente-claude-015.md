# Analise independente do Claude | rodada 015 (reapreciacao)

Limite de ancora declarado: o texto atual de `interpelacao-gemini-013.md` (commit `152345d`, Gemini `gemini-flash-latest`, terceira versao do mesmo arquivo, agora com tres objecoes sobre a proposta do juiz sem repeticao) estava no ramo e eu o li ao abrir a rodada, antes de gravar esta leitura. Para reduzir o efeito, a lista abaixo parte de `git`, do resultado da Muse e do codigo; nenhuma objecao numerada entra aqui. Numero 015: o Gemini reescreveu o arquivo 013 no lugar de novo; as minhas `rodada-013-claude.md` e `rodada-014-claude.md` respondem aos textos antigos e ficam como registro.

## 1. O que mudou desde o meu ultimo ataque (reapreciacao 014)

- `git diff 261496d HEAD -- 'prototipo/*.py' testes .github`: **vazio**. `prototipo/biblioteca.py`, `prototipo/motor.py`, testes e fluxos sao identicos ao que ataquei na rodada 012. Diferem so os meus ataques 013 e 014 e documentos. Nao ha construcao nova: o pacote `rodada-012-corrigir-e23-a-e25` segue tomado pela `muse1` (`tomada-rodada-012-corrigir-e23-a-e25.json`) e sem `resultado-muse-rodada-012.json`.
- O resultado mais recente da Muse e `resultado-muse-proposta-juiz-sem-repeticao.json`: proposta para analise, por ordem do dono (`ordem_do_dono` no proprio JSON), sem codigo. Pela regra 3 do desenho (ideia fora de escopo estaciona) e pela propria proposta (`proposta-juiz-sem-repeticao.md:3`: "nada entra no funcionamento sem o aceite do ciclo, com reproducao executavel"), ela nao e construcao a atacar com reproducao de falha; e desenho a analisar.
- Conclusao: reapreciacao, nao rodada. Nao soma nem zera rodada limpa. Contador de rodadas continua em 12.

## 2. Leitura da proposta do juiz sem repeticao

1. **O problema medido e real e tem forma verificavel.** O ataque 009 roda 2 a 8 mais a suite (`rodada-009-claude-ataque.py:292`, `:309` a `:311`), e os ataques 010, 011, 012 e 014 o chamam de novo. A contagem "sete vezes" depende de quais ataques o juiz local roda; vou conferir pelo texto dos arquivos, linha a linha, e nao pelo que a proposta diz delas.
2. **A chave do registro e a fraqueza provavel.** "Marca da arvore e marca do arquivo do ataque" nao cobre o que o ataque le **fora da arvore**: `FUSION_SENTINELA` (pasta externa, versao fixada por commit no CI), o historico do git (`git show 7281256:...`, `git diff 687ee1c HEAD`, em 009 e 010), variaveis de ambiente e a versao do Python. Mesma arvore, mesmo arquivo de ataque, veredito diferente: o registro aprovaria o que a execucao reprova. A pergunta 4 da proposta fala em "arquivos de dados e de estado", nao em ambiente e historico.
3. **Ataque nao deterministico.** A pergunta 2 cobre estado mutavel; nao cobre ataque cujo veredito depende de tempo ou de corrida (os meus ataques de concorrencia 012 a 014, 50 processos reais). Registrar uma unica passagem verde de ataque intermitente e falso verde. Hoje 002 a 011 nao sao intermitentes, mas a regra precisa dizer por que e quem decide.
4. **Estado novo compartilhado.** O registro de saidas e arquivo novo, escrito por processos de juiz. Pelas regras 19, 21 e 22 do desenho, tem de nascer com trava (`fcntl.flock`), temporario de nome unico, forma validada e prova com processos reais. A proposta nao especifica isso. Isso e exigencia de aceite, nao falha, enquanto nao existe codigo.
5. **Linhas citadas.** Conferir se `proposta-juiz-sem-repeticao.md:3` (que o `resultado-muse-proposta-juiz-sem-repeticao.json` cita como evidencia de todo o item `construido`) contem o que o item diz; pela regra 22, linha se confere pelo conteudo.

## 3. O que de fato esta de pe e o que nao

- E23, E24 e E25 continuam de pe em `prototipo/biblioteca.py:175`, `:163` (+`:169`), `:325`/`:334`; nenhuma linha dos `.py` mudou. A construcao nao esta limpa; rodadas limpas seguidas: 0.
- A proposta do juiz nao toca a correcao dos escapes e nao foi entregue no lugar dela: o commit `dfa94fd` so traz o `.md` e o `.json` da proposta, e a `muse1` tomou o pacote 14 segundos depois (`instante` `12:01:45-03:00` contra `12:01:31-03:00` do commit).

## 4. Hipoteses para o ataque 015

- P0: arvore de codigo inalterada; commit da proposta so traz os dois arquivos.
- P1: O1 (entrega nao corrige) - `estado.json` e `pacote-muse.json` seguem na tarefa de correcao; nenhum codigo do motor avanca estado por resultado de proposta; ver o que o fluxo faz com o resultado.
- P2: O2 - ataque intermitente real (concorrencia) varia de veredito entre execucoes na mesma arvore, logo registro de uma passagem pode aprovar o que a execucao reprova; `proposta...md:3` nao contem a frase que o Gemini lhe atribui.
- P3: O3 - estado compartilhado novo sem trava: prototipo do registro nos moldes da proposta perde escrita sob duas instancias reais; so analogia, nao e escape.
- P4: pergunta 4 da proposta - mesma arvore, ambiente diferente (`FUSION_SENTINELA`), veredito diferente.
- P5: contagem "sete vezes" e linhas citadas conferidas pelo conteudo.
