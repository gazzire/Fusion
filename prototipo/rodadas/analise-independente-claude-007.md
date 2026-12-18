# Analise independente | Claude | Rodada 007

Gravada antes de enfrentar as objecoes numeradas do Gemini.
Limite declarado sobre a ancora: a ordem de leitura da tarefa pediu
`interpelacao-gemini-007.md` junto com os demais arquivos, entao ele
entrou no meu contexto antes desta nota e nao posso jurar leitura sem
ancora. Cada hipotese sai do codigo e do resultado da Muse e vem
marcada como minha ou coincidente com o Gemini.

## Alvo

Correcao E7 e E8 da Muse (`b100e7f` e `739dc91`): normalizacao de
texto de fora, corpo dos tratamentos de erro sem poder levantar,
gravacao final atomica e juiz sem pular ataque ausente. Resultado:
`prototipo/rodadas/resultado-muse-rodada-006.json`.

## Leitura propria

1. **O que a correcao fecha.** `normalizar_texto`
   (`prototipo/interpelacao_gemini.py:96`), `imprimir_seguro` (`:117`),
   gravacao atomica (`:297`), tratamentos com `try` proprio (`:499`,
   `:518`, `:542`, `:567`), rede final por candidato (`:576`) e os
   quatro ataques sem guarda no juiz
   (`.github/workflows/claude-ataca.yml:70-73`). As linhas citadas pela
   Muse conferem com o arquivo. Testes: 45 verdes. Ataques 002 a 005:
   saida 0.
2. **K1 (minha): a licao da regra 14 foi aplicada em um arquivo so.**
   A regra diz que texto que vem de fora e vai para arquivo ou saida e
   normalizado antes de gravar. A correcao varreu
   `interpelacao_gemini.py`. O diario (`prototipo/diario.py:107-108`)
   grava em `utf-8` estrito o resultado de cada lado com
   `ensure_ascii=False`, e o motor faz o mesmo em
   `prototipo/motor.py:333,344,350,352`. Resposta de adaptador real
   com `"\ud800"` em JSON valido vira `str` com substituto isolado:
   a gravacao levanta `UnicodeEncodeError` depois da chamada paga e
   antes do registro. Hipotese: a retomada chama o lado de novo, o que
   quebra a invariante 9 (diario impede chamada repetida).
3. **K2 (minha): a prova do juiz depende de arquivos que a propria
   executora pode editar.** O juiz roda os ataques do ramo
   (`claude-ataca.yml:70-73`). Ataque ausente agora falha; ataque
   trocado por `sys.exit(0)` passa. Verifico se algum arquivo de ataque
   mudou desde `6596a03` (hipotese: nao mudou) e trato a troca como
   limite de desenho, nao como escape, porque so protecao de ramo ou
   dono de codigo fecha isso fora do repositorio.
4. **K3 (minha): o ataque 006 nao roda no juiz e o H4 dele envelheceu.**
   O fluxo roda 002 a 005. O 006 (E7 e E8) so tem os testes unitarios
   como guarda no CI. O H4 do 006
   (`prototipo/rodadas/rodada-006-claude-ataque.py:346`) compara com 42
   testes e a arvore tem 45: defeito de calibragem do meu ataque, nao
   da construcao.
5. **K4 (coincide com o Gemini): `gravar_ausencia_declarada` em falha de
   E/S.** `prototipo/interpelacao_gemini.py:654` chama a ausencia, que
   regrava pelo mesmo caminho (`:332`). Se o disco falha nas duas, a
   excecao sobe. A Muse declarou esse limite; a pergunta e se subir e
   erro ou sinal honesto.
6. **K5 (minha): `numero` e leituras de `main` ficam fora do `try`.**
   `ler(...)` e `int(dados["rodadas"])` com `Infinity`
   (`:284-293`) nao dependem do Gemini. Se confirmar, entra como limite:
   o motivo nao e texto de fora do Gemini e o passo fica vermelho.
7. **K6 (minha): o juiz acorda uma vez.** Conferir com os commits reais
   que `b100e7f` da `atacar=false` e `739dc91` da `atacar=true`
   (`claude-ataca.yml:42`), e que o `julgar` faz checkout do ramo
   (`ref: semente-001`) e nao do SHA que acordou.

## O que nao vou gastar tempo atacando

Normalizacao em si (`:96-115`): troca so o que o `utf-8` recusa e
mantem o resto. Ordem do `try` na chamada principal: o corpo de cada
`except` tem `try` proprio.
