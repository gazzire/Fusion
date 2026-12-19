# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante de integridade da entrega e persistência no diário (Regra 18 do Desenho):** A entrega de quem executa só pode ser consumida ou removida após o registro definitivo e atômico no diário de rodada.
2. **Invariante de validação estrita de tipos em decisões de fluxo (Regras 17 e 18 do Desenho):** Todo campo de resposta que desvia fluxo ou abre portão (`melhorias`, `de_pe`, `reproducao`, `concorda`) deve ter tipo validado e voto de veredito conferido estritamente com `is True`.
3. **Invariante de atomicidade da rodada e do gatilho (O ciclo automático, item 2):** A execução da Muse deve ser entregue em um único empurrão atômico contendo o pacote e o resultado.
4. **Invariante de repúdio a "limites declarados" por falta de gancho (Regra 18 do Desenho):** Limite declarado sob o argumento de que "não há gancho" no contrato não isenta escape nem fecha o ciclo.

---

### Objeções Concretas

#### 1. Remoção prematura do resultado da Muse antes do registro no diário
* **Evidência:** `prototipo/adaptadores/muse_estado.py:68`
* **Objeção:** O código apaga o arquivo de entrega logo após ler e validar a forma do JSON, antes de devolver o controle para o motor e antes de qualquer gravação em `prototipo/diario.py:158`. A Muse tentou classificar isso como "limite residual" sob a justificativa de que o diário não oferecia gancho. A Regra 18 do Desenho veda expressamente essa manobra ("A entrega de quem executa só é apagada depois de registrada no diário; limite declarado por 'não há gancho' passa pelo ataque"). Se o processo for interrompido entre a linha 68 do adaptador e o registro do diário, a entrega se perde sem deixar rastro.
* **Onde a prova é fraca:** Em `testes/test_forma_consenso_008.py:182`, a Muse testou apenas arquivos malformados permanecendo no disco. Não testou a falha do processo ou injeção de erro imediatamente após a leitura.
* **O que a reprodução deve testar:** Interromper a execução (simulando exceção ou queda) imediatamente após a linha `prototipo/adaptadores/muse_estado.py:68` e antes de `prototipo/diario.py:143`, comprovando que o arquivo foi apagado do disco sem que nenhum evento correspondente conste em `prototipo/rodadas/diario.json`.

#### 2. Ausência de validação de forma e conteúdo no campo `melhorias` da revisão final
* **Evidência:** `prototipo/motor.py:249`
* **Objeção:** O motor lê e processa o campo `melhorias` sem validar seu tipo interno. A Regra 18 exige que "todo campo da resposta de um papel que o motor lê para decidir (`melhorias`, `de_pe`, `reproducao`, `concorda`) tem tipo validado na entrada do adaptador e de novo no motor". O código valida apenas se a revisão como um todo é um objeto (`prototipo/motor.py:245`), mas se o campo `melhorias` contiver string crua, número, dicionário ou valores nulos, ele passa direto ou quebra o fluxo adiante sem o tratamento fechado exigido.
* **Onde a prova é fraca:** Em `testes/test_forma_consenso_008.py:87`, a Muse apenas enviou revisões que não eram dicionários (como listas ou strings puras). Não há teste com `melhorias` presente com tipos inválidos (ex.: `{"melhorias": "tudo certo", "de_pe": True}`).
* **O que a reprodução deve testar:** Passar payload de revisão final contendo `melhorias` como texto cru, inteiro e dicionário inválido, provando que `prototipo/motor.py:249` aceita a estrutura inválida sem levantar o erro de validação fechado.

#### 3. Campo `de_pe` com valor falso ou inválido não bloqueia o portão de consenso
* **Evidência:** `prototipo/motor.py:298`
* **Objeção:** Na abertura do portão de consenso, a checagem com `is True` foi aplicada de maneira isolada ao campo `concorda`, ignorando a validação mandatória de `de_pe is True`. Se uma revisão final indicar que o sistema não está de pé (`de_pe: False`), mas o consenso vier como `concorda: True`, o portão em `prototipo/motor.py:298` não impede a transição para conclusão. A Regra 18 determina que todo voto de veredito seja validado e exigido estritamente com `is True`.
* **Onde a prova é fraca:** O teste `testes/test_forma_consenso_008.py:60` foca unicamente na variação de valores do campo `concorda` (`"false"`, `"nao"`, `0`, `None`). Não existe caso de teste combinando `de_pe=False` com `concorda=True`.
* **O que a reprodução deve testar:** Injetar veredito de revisão final com `de_pe: False` associado a consenso com `concorda: True`, executando `prototipo/motor.py:298` e demonstrando que o motor avança indevidamente em vez de travar o ciclo.

#### 4. Ruptura da entrega em empurrão único e contorno manual de permissão do CI
* **Evidência:** `.github/workflows/claude-ataca.yml:76` e declaração de limite no resultado referente ao hash `56ba0d2de959ea812e42364f57e351674897063c`
* **Objeção:** O Desenho oficial fixa que a Muse entrega a rodada "num único empurrão" (O ciclo automático, item 2). A Muse admitiu ter feito dois registros no ramo (commit manual pela interface web devido ao erro 403 e posterior empurrão do resultado). A automação não pode depender de intervenções manuais avulsas na interface web para contornar permissões de workflow, nem gerar múltiplos disparos intermediários.
* **Onde a prova é fraca:** Não há teste que garanta a integridade do ciclo quando o branch recebe empurrões parciais ou commits avulsos sem o arquivo de resultado acoplado.
* **O que a reprodução deve testar:** Executar o gatilho de validação simulando empurrão que contenha alteração de `.github/workflows/claude-ataca.yml` sem o respectivo `resultado-muse-*.json` no mesmo commit, avaliando se o orquestrador acorda fora de hora ou se perde a sincronia de diário.

#### 5. Fechamento arbitrário de disputas sem suíte de ataque íntegra
* **Evidência:** `prototipo/disputas.py:86` e fechamento das disputas 17 a 20 citado em `prototipo/rodadas/disputas.json`
* **Objeção:** A Muse declarou fechadas as disputas 17 a 20 com base na alegação de que o ataque 008 retornou código 1 "apenas por descalibragem do Q8". Pela regra do processo, disputas não são encerradas com dissenso pendente e suíte oficial saindo com código de erro. Fechar disputa enquanto o ataque executável do Claude acusa código 1 viola o critério objetivo de término.
* **Onde a prova é fraca:** A prova da própria Muse confessa em `prova.ataque_rodada_008` o "Codigo de saida 1".
* **O que a reprodução deve testar:** Rodar o teste de integridade das disputas contra o script de ataque oficial `rodada-008-claude-ataque.py` e demonstrar que o fechamento em `prototipo/rodadas/disputas.json` ocorreu com a reprodução ainda retornando status de falha (código 1).
