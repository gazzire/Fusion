# Rodada 024 | Claude | ataque, revisao final e consenso

Contador do estado: 20. Alvo: entrega da Governanta (`3e1e8a0`) sobre o pacote 024; interpelacao do Gemini mais recente: `interpelacao-gemini-020.md` (registrada em `a424c34`). Reproducao: `python3 -I prototipo/rodadas/rodada-024-claude-ataque.py` (congelada pelo hash `3e1e8a0`; sai 1 por E58 e E59).

## Invariantes (semente-001)

1. GitHub e o portal: respeitada; so empurro no ramo `semente-001`, sem fundir.
2. Claude so raciocina: respeitada; o ataque so le, roda a prova em arvore temporaria e nao constroi. A prova v2 vai para a Muse.
3. Sentinela somente leitura: respeitada; `sentinela/` nao foi tocado.
4. Ataque so vale com reproducao: respeitada; cada item abaixo cita saida do ataque. O que so reproduz o efeito, mas segue o pacote, esta como limite, nao escape.
5. Parada: contador 0 limpas; nao paro.
6. Credencial: nenhuma lida nem gravada.
7. Sem chamada paga: respeitada.
8. Fusao so do dono: respeitada.
9. Orquestrador acorda so por resultado da Muse: respeitada (o pacote 025 e o proximo passo da Muse).
10. `allowed_bots`: nenhum fluxo tocado.

## Evidencia (arquivo::simbolo#impressao ou arquivo:linha)

- `prototipo/rodadas/resultado-governanta-rodada-024-provas-e56-e57-so-arquivos-novos.json::construido#provas/aceitacao_e56_e57.py:execucao` (item sem linha).
- `prototipo/governanta_github.py:900` (`construído.extend(parcial.get("construido", []))`, sem conferencia) e `:389` (a forma so existe no prompt).
- `provas/aceitacao_e56_e57.py:76` (`sys.exit(1)` incondicional), `:8` (`sys.modules['g'] = s.loader.exec_module(g)`), `:61` e `:72` (`except BaseException`).
- `testes/test_aceitacao_e56_e57.py:10` e `:26` (os dois testes, sem `returncode`).

## Escapes confirmados

| Id | Falha | Reproducao | Dono |
|---|---|---|---|
| E58 | `construido` com `provas/aceitacao_e56_e57.py:execucao`; o fluxo copia sem conferir | `CONFIRMADO \| E58 construido` | modelo (pacote pedia `:<linha>`); conferencia no fluxo e do dono (regra 27) |
| E59 | prova sai 1 sempre; na arvore vigente `9a03786` imprime NAO CONFIRMADO nos dois e sai 1, igual a NAO RODOU | `CONFIRMADO \| E59 exit code` | construcao (contrato: 0 se nenhum se confirma) |

E56 e E57 (contados na 023, do dono, regra 27): persistiam em `3e1e8a0` (`PERSISTE | E56 | CaminhoRepetido`, `PERSISTE | E57`) e o dono os corrigiu em `9a03786` enquanto eu atacava; refiz o ataque na arvore vigente (regra 31): `INFO | R4 | NAO CONFIRMADO | E56` e `E57`, suite 792 OK. Disputas 91 e 92 fechadas. Na arvore vigente a prova v1 real sai 1 com NAO CONFIRMADO nos dois: o E59 reproduz sem stub.

## Limites reproduzidos, do meu pacote 024 (nao escapes)

- `sys.modules['g']` fica `None` (`LIMITE REPRODUZIDO | N1`); sem efeito hoje.
- Excecao espuria vira `CONFIRMADO | E56 | KeyError` e `NAO CONFIRMADO | E57` (`O2`, `O3b`): o contrato 024 mandou "CONFIRMADO se lancar" e "senao NAO CONFIRMADO".
- Teste verde com prova que sai 3 (`O4`): o contrato 024 mandou nao afirmar o veredito.

## O que esta de pe

- Escopo: so `provas/aceitacao_e56_e57.py` e `testes/test_aceitacao_e56_e57.py` de codigo no commit (`R1` NAO CONFIRMADO); o resto e sistema da Governanta.
- `tarefa` do resultado igual a do pacote e `testes_ok` true (`R2`).
- Suite: 789 testes OK em `3e1e8a0` e 792 na arvore vigente `9a03786`, piso 789 (`R10`), com `anti-surto` e `conexao-viva` instalados.
- Os dois testes existem nas linhas citadas (10 e 26) e a prova roda ponta a ponta contra a arvore vigente.

## Objecoes do Gemini (020)

1. **O1 confirmada**: o item `:execucao` e invalido (E58). Dois desvios da objecao: `RESULTADO DA MUSE::...` nao resolve como arquivo (o resultado e da Governanta, regra 31d) e o commit `f7dbeba` que ela manda usar como diff e a base e nao traz a prova (`INFO | R3c ... False`); o diff certo e `3e1e8a0`.
2. **O2 reproduzida como limite do contrato**: com `KeyError` espurio a prova diz `CONFIRMADO | E56 | KeyError`. Nao e escape da construcao, o pacote mandou isso; corrijo no pacote 025.
3. **O3 nao confirmada no que afirma**: com excecao so na P57 a prova nao quebra, emite `NAO CONFIRMADO | E57` (rc 1). O mascaramento oposto e real e esta no limite acima.
4. **O4 reproduzida como limite do contrato**: teste verde com prova que sai 3. O pacote 024 mandou nao afirmar o veredito; o 025 liga o teste ao codigo de saida.

## Escapes de revisao final

Nada alem de E58 e E59. A melhoria (E58 no fluxo: conferir cada item de `construido` antes de gravar) vai para o dono; nao e pedida ao modelo.

## Veredito e consenso

- Juiz: pendente (CI julga no push). Conjunto escondido: nao rodado, construcao reprovada.
- Rodada com escape confirmado: **nao limpa**. Limpas seguidas: 0 de 2.
- Consenso do Claude: **diverge da entrega** (E58, E59); concorda que o escopo e a suite estao certos. A divergencia tem reproducao; reabre a rodada. Dissenso do Gemini sobre O2 a O4 preservado (disputa 95).
- Proximo passo: pacote 025 (`pacote-muse.json`): prova v2 em arquivos novos, `construido` so com linha numerica. Passou por `planejar` (aprovado; arquivos e `test_aceitacao_E59` iguais aos das instrucoes) e cabe nos 8000 caracteres enviados (6359).
