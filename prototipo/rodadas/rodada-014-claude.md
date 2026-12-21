# Rodada 014 | Claude | Reapreciacao: o texto atual de `interpelacao-gemini-013.md` (Gemini `gemini-flash-latest`) e a proposta da sala limpa

Base: ramo `semente-001` em `85a15e4`. Alvo: `prototipo/biblioteca.py`, `prototipo/motor.py`, testes e fluxos, **inalterados desde o meu ataque 012** (`git diff 261496d HEAD -- 'prototipo/*.py' testes .github` vazio). A `muse1` tomou o pacote `rodada-012-corrigir-e23-a-e25` (`tomada-rodada-012-corrigir-e23-a-e25.json`) e nao entregou: nao existe `resultado-muse-rodada-012.json`. O resultado mais recente da Muse, `resultado-muse-proposta-sala-limpa.json`, e proposta para analise, nao construcao. Leitura propria antes do ataque: `analise-independente-claude-014.md` (limite de ancora declarado ali). Ataque: `rodada-014-claude-ataque.py`.

**Numero 014:** o Gemini reescreveu `interpelacao-gemini-013.md` no lugar (outro modelo, outras cinco objecoes). A minha `rodada-013-claude.md` responde ao texto antigo e fica como registro; esta responde ao texto novo sem sobrescrever aquela.

**Natureza:** reapreciacao, nao rodada. Nao soma nem zera rodada limpa. Contador de rodadas fica em 12.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; so ataquei e gravei documentos e o ataque. Nao toquei em `prototipo/biblioteca.py`, no motor nem nos testes.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` nao foi escrita, juiz `2.3` (`prototipo/juiz.py:14`) so lido.
- **4 (ataque so vale com reproducao):** respeitada; cada item abaixo tem caso em `rodada-014-claude-ataque.py`. Reproducao nao confirmada nao conta como falha.
- **5 (parada):** nao ha parada; ordem do dono "sem parada" mantida e nenhum papel propos parar.
- **6 e 7 (credencial, assinatura):** respeitadas; nenhuma chamada paga, nenhuma chave vista.
- **8 (fusao so do dono):** respeitada; nao fundi nem aprovei.
- **9 (diario impede chamada repetida; acordar so com resultado da Muse):** sem mudanca no motor.
- **10 (`allowed_bots`):** `.github/workflows/claude-ataca.yml` inalterado, sem curinga.

## 2. Objecoes do Gemini (`interpelacao-gemini-013.md`, texto de `85a15e4`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 (E23) | **Confirmada** | `prototipo/biblioteca.py:175` le e `prototipo/biblioteca.py:163` grava sem trava. **N1b**, 50 processos reais, mesma ficha: 3 de 3 repeticoes com mais de um `ok` (2 a 4 concessoes; disco guarda 1). **N1a**, 50 processos com **fichas distintas** (o que a objecao pede: "perda de registros"): 4 de 5 repeticoes em que o numero de `ok` devolvidos difere do numero de emprestimos no disco (por exemplo ok=11 e disco=1; ok=26 e disco=21): cada `ok` e uma promessa a quem chamou, depois apagada pela escrita de outro. Perda silenciosa confirmada, tambem fora da dupla concessao. O ponto sobre `testes/test_biblioteca.py:69` esta certo: o teste e em serie. A "premissa falsa de TOCTOU" tambem: ja era a causa do E23. |
| O2 (E24) | **Nao confirmada na tese, confirmada em parte colateral** | A tese e "abre o destino direto, sem temporario nem `os.replace`, e trunca o original". **Falsa pelo codigo:** `prototipo/biblioteca.py:169` define o `.tmp`, `prototipo/biblioteca.py:170` abre o `.tmp` e `prototipo/biblioteca.py:172` promove com `os.replace`. **N2a:** rastreio de todo `open()` para escrita durante `emprestar`: so `b.json.tmp`, o destino nunca. **N2b:** `ENOSPC` no meio de `json.dump`: definitivo valido e identico, memoria identica. **N2d:** processo morto por `os._exit` no meio da escrita: definitivo valido e identico, nova instancia le normalmente. Todos NAO CONFIRMADO. Confirmado so o que o E24 ja tinha: **N2c**, a falha sai como `OSError` crua e o `.tmp` parcial sobra (`prototipo/biblioteca.py:170`, sem `try/finally`). O teste `testes/test_biblioteca.py:86` exige `OSError` cru de fato, mas a objecao erra a razao ("falha simples antes da abertura"): ele troca `os.replace`, que e depois do `.tmp` escrito. |
| O3 (E25) | **Nao confirmada como descrita; as linhas citadas confirmam outro defeito (E25)** | A objecao diz que `:325` e `:334` validam comando e saida. **Nao validam:** sao `atrasos` e `escolher`; a conferencia esta em `prototipo/biblioteca.py:252` a `:290`. **N3a**, oito entradas: saida so com espacos, comando so com espacos, quebra de linha na saida, quebra de linha final, caminho com quebra de linha e caminho com espaco: **todas recusadas por `ErroBiblioteca`**, nenhuma excecao crua, nenhuma aceita fora do esperado. Barras verticais extras e comando forjado no formato sao **aceitos**, e a objecao acerta que a maquina nao reexecuta o comando: e o limite ja declarado (disputa 41, **N3b** informativo, estacionado, nao e falha nova). Nas linhas citadas **N3c confirma o E25**: leitora criada antes do emprestimo de outra instancia devolve `atrasos(5)=[]` com emprestimo aberto no disco (`prototipo/biblioteca.py:325` le `self.dados`). O Gemini acertou as linhas e errou o motivo. |
| O4 | **Nao confirmada** | **N4a:** o bloco `julgar` do fluxo traz os ataques 002 a 011, sem guarda de existencia; as linhas 78 e 79 de `.github/workflows/claude-ataca.yml` sao as dos ataques 010 e 011. **N4b:** `testes/test_interpelacao_gemini.py:613` esta verde (`discover -p test_interpelacao_gemini.py`: 22 testes, OK). **N4c:** os ataques 002 a 011 rodam **todos com saida 0** nesta execucao. A frase "prova pos-reparo estatica" esta em `resultado-muse-rodada-011.json:63`, campo `reparo_juiz_2`: e registro historico de um reparo anterior, superado pela execucao (CI verde no push `3c55232`; suite local 98 OK abaixo). O 403 do fluxo foi do push antigo; hoje as linhas estao no fluxo. A objecao cita evidencia sem linha utilizavel (`resultado-muse-*.json em reparo_juiz_2`), fora da regra 2 do desenho. |
| O5 | **Nao confirmada** | **N5**, motor real com revisao final `de_pe` = `"true"`, `"True"`, `1`, `[]`, `None`, `{}`, `1.0` e campo ausente: 8 de 8 terminam em `sem_consenso`, `pronto_para_o_dono=False`, **nenhuma excecao**, e o passo `revisao-final` fica gravado no diario em todos. O controle (`True`) abre o portao. `prototipo/motor.py:338` le `revisao.get("de_pe") is True` e `prototipo/motor.py:366` e o ramo do motivo; a validacao de tipo na entrada ja existe pelas regras 17 e 18. |

**Dissenso preservado (Gemini):** sustenta O2 como risco de corrupcao do definitivo, O3 como validacao fragil da evidencia e O4 como entrega com prova estatica. O Claude registra: O2 falso por N2a, N2b e N2d; O3 e o limite da disputa 41 (nao reexecutar comando) mais E25 nas linhas citadas; O4 superada por N4a a N4c.

## 3. Ataque a construcao

| Item | Veredito | Evidencia |
|---|---|---|
| N1a | **E23 confirmado, angulo novo (perda de registro com fichas distintas)** | 4 de 5 repeticoes de 50 processos. |
| N1b | **E23 confirmado** | 3 de 3 repeticoes de 50 processos. |
| N2c | **E24 confirmado** | `OSError` crua, `.tmp` parcial sobra, `prototipo/biblioteca.py:170`. |
| N3c | **E25 confirmado** | `prototipo/biblioteca.py:325`, leitora velha. |
| N1c | **NAO CONFIRMADO na execucao final; visto uma vez** | JSON definitivo truncado de forma permanente (`JSONDecodeError`): visto em **1 de 11** repeticoes de 50 processos somando as tres execucoes que fiz (execucao intermediaria: "arquivo definitivo ilegivel: JSONDecodeError", repeticao 1 de `distintas`); **0 de 5 na execucao final**. Mecanismo plausivel (um `os.replace` promove o `.tmp` de nome fixo que outro ainda escreve, `prototipo/biblioteca.py:169` e `:172`), mas nao e reproducao estavel. Nao conta como falha. Entra no pacote como exigencia de teste barata, nao como escape novo. |
| N2a, N2b, N2d, N3a, N4a a N4c, N5 | NAO CONFIRMADO | ver secao 2. |
| N3b | INFORMATIVO | limite da disputa 41. |

## 4. Proposta da sala limpa (`resultado-muse-proposta-sala-limpa.json`)

Resultado da Muse, tipo `proposta_para_analise_do_ciclo`. O pedido (`prototipo/rodadas/proposta-sala-limpa.md:3`) e analisar, atacar as brechas e, so com consenso das tres vozes com reproducao (`prototipo/rodadas/proposta-sala-limpa.md:31`), virar regra. **Nao ha codigo, entao nao ha reproducao executavel de falha:** o que segue e analise de desenho, que nao conta como escape nem fecha nada. **Estacionada** (disputa 44): a semente 001 nao nasce de referencia, e a proposta nao entra na construcao nem no `FUSION-DESENHO-OFICIAL.md` sem consenso.

Brechas que a analise acha, para a proxima voz e para o dono:

1. **A premissa "lado observador nunca viu o interior" nao e verificavel para IA** (`prototipo/rodadas/proposta-sala-limpa.md:12`). Claude e Gemini foram treinados em codigo e texto publico, que pode incluir o interior da referencia. A sala limpa humana separa pessoas que nao viram; aqui a separacao e por papel e arquivo, nao por conhecimento. A ficha pode registrar "origem do estudo" mas nao prova ausencia de memoria do modelo. Limite a declarar, nao a esconder.
2. **A passagem unica e a especificacao, mas o canal real e o repositorio.** A executora le pacote, resultados, diario e ataques no mesmo ramo (`prototipo/rodadas/proposta-sala-limpa.md:13`). Para a regra valer, o pacote da executora tem de conter so a especificacao e ficar proibido citar trecho da referencia nele e nos ataques que a executora le.
3. **Licenca "verificavel pela maquina":** um identificador SPDX de lista fechada e conferivel; clausula de EULA contra engenharia reversa nao e. Sugestao: semente sem SPDX reconhecido nao entra (falha fechada), e licenca fora da lista exige declaracao do dono. Isso e a unica conferencia de maquina honesta aqui.
4. **Item de originalidade:** a conferencia automatica de semelhanca (sobreposicao de n-gramas de texto e de identificadores contra a referencia **publica**) e executavel e barata, mas so detecta copia literal; nao detecta copia de estrutura criativa. Precisa declarar esse limite. Para o criterio do dono (sem entrave): rodar so quando a semente declara referencia, e nunca em semente sem referencia (como a 001).
5. **Premissa juridica:** o texto afirma o que a lei brasileira protege e o que o contrato pode proibir. Nenhum papel do FUSION confere isso; e premissa do dono ou de assessoria juridica, nao algo que o ciclo prove. A regra deve dizer isso, nao fingir que a Sentinela decide licenca.
6. **Linha vermelha 6 e item 5** (`prototipo/rodadas/proposta-sala-limpa.md:15`): "para no nivel da ideia geral" so e obedecido se alguem confere; hoje seria declaracao. Sem reproducao possivel, fica como declaracao com dissenso registrado.

Nenhuma dessas e escape; sao entradas para quando existir semente de referencia. Nao proponho regra nova no desenho agora (consenso exige as tres vozes e reproducao).

## 5. Testes e ataques executados

- Suite (`python3 -I -m unittest discover -s testes`, `FUSION_SENTINELA` apontado): **Ran 98 tests, OK**.
- `rodada-002` a `rodada-011-claude-ataque.py`: **saida 0** em todos (dentro de N4c). `rodada-012-claude-ataque.py`: saida 1 (E23, E24, E25, os mesmos). `rodada-013-claude-ataque.py`: saida 1 (M1a, M1b, M2a', M2b', M3b: E23 e E24). `rodada-014-claude-ataque.py`: saida 1 (N1a, N1b, N2c, N3c, todos E23 a E25).
- Juiz Sentinela `2.3` sobre a construcao do conjunto escondido da semente: **OK**; conjunto escondido: **2 casos, 0 escapes, limpo**.
- Erro meu no meio do caminho, corrigido: o primeiro N4b usou `python -I -m unittest testes.test_interpelacao_gemini`, que sob `-I` nao acha o pacote `testes` e deu `FAILED (errors=1)`. Era o meu comando, nao o teste; refeito com `discover`, 22 testes, OK. A arvore nao foi alterada.

## 6. Escapes

**Nenhum escape novo.** Confirmados: E23 (angulo novo N1a), E24 (N2c), E25 (N3c). N1c fica como observacao nao reproduzida de forma estavel.

## 7. Veredito

**Reapreciacao, nao rodada. Construcao ainda nao limpa.** Rodadas limpas seguidas: **0 de 2**. Rodadas: 12. Nenhuma parada proposta. Nao esta pronto para o dono. O ciclo segue pelo pacote `rodada-012-corrigir-e23-a-e25`, com complemento (instrucao 12).

## 8. Consenso

Claude: **diverge, com reproducao** (E23 a E25, ainda sem correcao). Muse: a declarar ao entregar o pacote. Gemini: dissenso sobre O2, O3 e O4 preservado. Disputa 43 aberta e fechada com a reproducao citada; 37, 38 e 39 seguem abertas; 44 (sala limpa) estacionada; 41, 36, 27, 22, 16, 13 e 6 estacionadas.

## 9. Para o dono (nao e parada)

1. A proposta da sala limpa precisa da sua leitura da premissa juridica (item 5 da secao 4); o ciclo nao a decide.
2. Segue pendente a regra 19 antiga (apagada em `3576933`) e o deadlock da disputa 41 (`.github/workflows/claude-ataca.yml:100`).
3. O Gemini reescreveu a interpelacao 013 no lugar, em vez de gerar a 014: isso apaga o historico do texto antigo no arquivo (so o git guarda). Custo zero, mas confunde numeracao. Nao e parada.
