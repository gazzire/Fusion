# Rodada 004 | Claude | Ataque à construção da Muse

Base: ramo `semente-001` em `b874c43`. Resultado da Muse lido: o mais recente por instante gravado, `resultado-muse-correcao-gemini.json` (16:30 -03:00). A correção do B1 (`resultado-muse-rodada-003.json`) também foi atacada nesta rodada, pois a rodada 003 só tinha atacado a construção anterior a ela.

## 1. Invariantes tocadas

- **Selo de modo (critério 9):** respeitada. `rodada-003-claude-ataque.py` sai 0 (B1 fechado), `rodada-002-claude-ataque.py` A1, A2 e A3 passam. O selo em `prototipo/motor.py:131-145` é quase tautológico, porque o modo já está na chave (`prototipo/diario.py:39-48`); protege contra regressão, não contra agente que declara `real=True` sem trabalhar. Limite declarado, sem reprodução nova.
- **Diário impede chamada repetida (invariante 9):** respeitada (A2).
- **Acordar só com resultado da Muse (invariante 9):** respeitada; o fluxo filtra por caminho em `.github/workflows/claude-ataca.yml:14-15` (o `paths`) e pela guarda.
- **Ninguém aprova o próprio trabalho / só o dono funde / nada na main:** respeitada. O Claude não executou construção, não tocou na Sentinela (lida somente em `sentinela/`, commit fixado `c143fe7`).
- **Parada por duas limpas + escondido limpo (invariante 5):** não atingida; ver seção 5.
- **Interligar todas as IAs (semente):** tocada e **não respeitada** pelo lado do Gemini: E1 a E3 abaixo.

## 2. Interpelação do Gemini

`prototipo/rodadas/interpelacao-gemini-004.md:3`: **ausência declarada**, erro 404 do modelo `gemini-2.5-flash`. Não há objeção numerada para enfrentar. Registrado aqui e em `prototipo/rodadas/disputas.json`. Ausência não é voto a favor nem contra: a rodada segue sem a interpelação. A causa da ausência é o escape E1.

## 3. Testes e ataques executados

- `python3 -m unittest discover -s testes`: **23 testes, OK**. A Muse declarou 25 em `resultado-muse-melhorias-processo.json:12`. Contagem real: 23 (18 da suíte do diário/motor/adaptadores mais 5 de disputas). Segunda contagem declarada errada seguida; limite registrado, sem falha de comportamento.
- `rodada-002-claude-ataque.py`: A1, A2, A3 passam; F2, F3, F6 seguem fora da semente por ora (saída 0).
- `rodada-003-claude-ataque.py`: PASSA B1 (saída 0).
- `rodada-004-claude-ataque.py`: **saída 1, 5 reproduções confirmadas** (G1, G2, G3a, G3b, G4) e 2 informativos (G5 contagem, G6 teste ausente).
- Juiz Sentinela (fixada em `c143fe7`): OK. Conjunto escondido da semente: 2 casos, 0 escapes (`prototipo/juiz.py:58-69`).

## 4. Escapes confirmados

| # | Reprodução | Evidência | O que falha |
|---|---|---|---|
| **E1** | G1 | `prototipo/interpelacao_gemini.py:58-63,206-220`; `interpelacao-gemini-004.md:3` | A lista da conta traz `gemini-2.5-flash`, que responde 404 na chamada. O script escolhe esse primeiro modelo e, no 404, grava ausência sem tentar o próximo. Com `gemini-3.5-flash-lite` vivo na mesma conta, nunca é tentado. A correção declarada não corrige: o Gemini fica ausente em toda rodada. |
| **E2** | G2 | `.github/workflows/claude-ataca.yml:98-100` | O resultado da Muse afirma (`resultado-muse-correcao-gemini.json:1`, terceiro item de `construido`) que `claude-ataca` roda mesmo se `gemini-interpela` falhar. O commit `32b1abf` não tocou o fluxo. O `if` não tem `always()`/`!cancelled()`: falha do Gemini pula o Claude em silêncio, o travamento original. |
| **E3** | G3a, G3b | `prototipo/interpelacao_gemini.py:221,64` | `ConnectionResetError` na leitura e `RuntimeError` de `escolher_modelo` (conta sem modelo flash) escapam: nenhum arquivo de ausência, saída 1. Com E2, o ciclo para sem aviso. |
| **E4** (baixa) | G4 | `prototipo/interpelacao_gemini.py:99` | Instante comparado como texto: fusos misturados escolhem o resultado mais antigo. Risco latente, todos os resultados atuais usam -03:00. |

Alarme falso: nenhum. A prova "seis de seis casos" da Muse não está em `testes/` (G6): não é falha de comportamento, é prova não reproduzível no ramo.

**Atualizacao no empurrao:** a Muse corrigiu E2 no commit `d86a064` (`.github/workflows/claude-ataca.yml:100`) enquanto esta rodada fechava; G2 deixou de se confirmar e a disputa 3 foi fechada com essa reproducao. A rodada continua nao limpa: o escape existia na construcao atacada e restam E1, E3 e E4 reproduzidos.

## 5. Veredito

Rodada **não limpa**: 4 escapes confirmados (E1 a E3 e E4 de baixa gravidade). Juiz OK, conjunto escondido limpo, mas a regra exige rodada sem escape confirmado. Rodadas limpas seguidas: **0 de 2**. A correção do B1 está de pé.

## 6. Consenso

Claude: **diverge, com reprodução** (E1 a E4). A rodada reabre na fatia da interpelação do Gemini. Muse: a declarar na correção. Nenhuma parada proposta. Não está pronto para o dono. Disputas 2 a 5 abertas, disputa 6 estacionada (Interactions API), disputa 1 segue fechada. Pacote de correção em `prototipo/rodadas/pacote-muse.json`.
