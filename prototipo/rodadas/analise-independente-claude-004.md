# Analise independente | Claude | Rodada 004

Gravada antes de enfrentar a interpelacao do Gemini. A interpelacao
mais recente (`prototipo/rodadas/interpelacao-gemini-004.md:3`) e
ausencia declarada: nao traz objecao nenhuma para ancorar a leitura.

## Leitura propria da construcao

Alvo: o resultado mais recente da Muse por instante gravado,
`resultado-muse-correcao-gemini.json` (16:30 -03:00), mais a correcao
do escape B1 (`resultado-muse-rodada-003.json`, 15:30) que o Claude
ainda nao tinha atacado.

1. **Correcao do B1 (diario por modo).** `prototipo/diario.py:39-48`
   poe papel e modo na chave; `diario.py:72-84` so devolve registro do
   mesmo modo; `motor.py:110-129` deriva o modo do papel atual. Leitura:
   o B1 original fecha. O selo `motor.py:131-145` e quase tautologico:
   como o modo esta na chave, a origem de um papel real e sempre real.
   O selo so protege contra regressao futura, nao contra um agente que
   declara `real=True` sem trabalhar de verdade (limite ja conhecido).
2. **Correcao da interpelacao do Gemini.** O desenho do conserto
   (`interpelacao_gemini.py:40-67`) escolhe o modelo pela lista da
   conta e pega o primeiro da preferencia. Suspeita: a lista de uma
   conta pode trazer modelo que ela ja nao aceita para chamada (a
   mensagem de erro do 404 diz exatamente isso). Se for assim, o modelo
   escolhido e o mesmo que falha, e o script so troca o erro de excecao
   por ausencia declarada. Para conferir: a ausencia da rodada 004
   (`interpelacao-gemini-004.md:3`) cita justo `gemini-2.5-flash`, o
   primeiro da lista de preferencia (`interpelacao_gemini.py:31`).
3. **Afirmacoes do resultado da Muse que nao vejo no ramo.** O
   resultado diz que o trabalho `claude-ataca` roda mesmo se
   `gemini-interpela` falhar (`resultado-muse-correcao-gemini.json`,
   terceiro item de `construido`). O commit `32b1abf` so toca
   `interpelacao_gemini.py` e o resultado. Preciso conferir o fluxo
   `.github/workflows/claude-ataca.yml:98-100`. O mesmo vale para a
   prova "seis de seis casos": nao ha teste de interpelacao em
   `testes/`.
4. **Contagem de testes.** O resultado das melhorias declara vinte e
   cinco testes (`resultado-muse-melhorias-processo.json`); contagem
   propria pelo `unittest discover` fica para o ataque.
5. **Escolha do resultado mais recente.** `interpelacao_gemini.py:76-100`
   compara o instante como texto. Vale so com o mesmo fuso; suspeito de
   ordem errada com fusos misturados.
6. **Fragilidade de tratamento de erro.** `interpelacao_gemini.py:206-229`
   trata `HTTPError` e `URLError`/`TimeoutError`. Falha de leitura
   (conexao cortada no meio) ou `RuntimeError` de `escolher_modelo`
   (linha 64) pode escapar e derrubar o trabalho.
7. **Motor.** `motor.py:197` conta como escape qualquer ataque com
   `reproducao` truthy; ataque sem reproducao e sem declaracao conta
   como limpo (relacionado ao F2/F3/F6 ja registrados como fora de escopo).

## O que e hipotese e o que vira ataque

Itens 2, 3, 4, 5 e 6 viram reproducao executavel. Item 1 e item 7 ficam
como limite declarado (ja conhecido ou fora do escopo da semente nesta
fatia).
