# Analise independente | Claude | Rodada 009

Alvo: `resultado-muse-rodada-008.json` (21:16 -03:00), a correcao `17bdfdd` (mais `56ba0d2`, so o fluxo) e o reparo `f82168f` do Q8.

**Limite de ancora, declarado:** a interpelacao do Gemini (`interpelacao-gemini-009.md`) entrou no meu contexto na leitura inicial, antes desta analise. Para reduzir a ancora, parti da pergunta que a regra 17 deixou aberta: "o motor valida a forma de cada campo que decide o caminho, ou so o tipo do objeto?". Cada hipotese foi sondada antes de entrar no ataque.

## Leitura propria da construcao

A correcao do E10 a E13 esta de pe no que se propos: `forma_consenso` (`prototipo/adaptadores/base.py:82`), `exigir_objeto` (`prototipo/adaptadores/base.py:103`), portao `is True` (`prototipo/motor.py:298`), validacao antes de apagar (`prototipo/adaptadores/muse_estado.py:68`), gravacao atomica (`prototipo/disputas.py:86,103`). Os 67 testes passam, os ataques 002 a 008 saem 0, as 42 citacoes do resultado existem e as chaves que conferi batem com a afirmacao. Isto eu nao contesto.

O que me parece aberto, em ordem de peso:

- **S1. O campo que escolhe o caminho depois da revisao final nao tem tipo.** `prototipo/motor.py:247` faz `revisao.get("melhorias") or []` e itera em `:249`. A correcao validou so que a revisao e objeto. `melhorias` como texto ("nenhuma", plausivel para um modelo) vira uma correcao por letra; como numero levanta `TypeError` fora do `ErroAdaptador`, e o diario ja guarda a revisao invalida, entao a retomada repete o erro. Mesma classe da regra 17.
- **S2. `de_pe` nunca e lido.** Nenhuma ocorrencia em `prototipo/motor.py`. O revisor pode declarar `de_pe: false` sem melhorias e o portao abre. O portao do consenso foi fechado; o voto do revisor, nao.
- **S3. Janela entre apagar e registrar.** `prototipo/adaptadores/muse_estado.py:68` apaga antes de o motor registrar (`prototipo/diario.py:143`). A Muse declarou como limite, dizendo nao haver gancho. Hipotese: o gancho existe no motor (`prototipo/motor.py:125`).
- **S4. Diario com linha final cortada.** `prototipo/diario.py:101-107` faz `json.loads` em cada linha sem tolerar a ultima truncada. Pre-existente, falha alta, fora do que a rodada 008 tocou.
- **S5. Calibragem do meu Q8.** O `rodada-008-claude-ataque.py` exigia 51 testes fixos enquanto o meu proprio pacote pedia testes novos (item 6). Erro meu, reparado em `f82168f`.
- **S6. Provas da Muse.** Contagem 67 e "13 de 14 testes quebram antes" precisam conferir por maquina; segredo nao pode aparecer em `prototipo/configuracao.py:60`.

## Coincidencias com o Gemini (lidas depois)

O1 coincide com S3; O2 com S5 (e levanta processo, nao codigo); O3, O4 e O5 eu nao tinha levantado. S1, S2, S4 e S6 sao minhas e o Gemini nao as viu.

## Limites desta leitura

Nao rodei o CI do GitHub; o fluxo e avaliado pelo texto e pelos registros. O motor nao e chamado pelos fluxos hoje: o ciclo anda pelos fluxos e pela Muse, entao os defeitos do motor valem para o prototipo e para quando ele for ligado.
