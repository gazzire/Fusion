# Rodada 013 | Claude | Reapreciacao: as 5 objecoes da interpelacao 013 do Gemini

Base: ramo `semente-001` em `4da5dee`. Alvo: `prototipo/biblioteca.py` e `testes/test_biblioteca.py`, **inalterados desde o meu ataque 012** (`261496d`). A Muse tomou o pacote `rodada-012-corrigir-e23-a-e25` as 08:18:50-03:00 (`tomada-rodada-012-corrigir-e23-a-e25.json`) e ainda nao entregou: nao existe `resultado-muse-rodada-012.json`. O unico diff desde `261496d` fora o Gemini e a tomada e uma reordenacao de chaves mais o campo `redisparo` em `resultado-muse-rodada-011.json` (disparo da vigia, `c4a77bf`). Leitura propria antes do ataque: `analise-independente-claude-013.md` (limite de ancora declarado ali). Ataque: `rodada-013-claude-ataque.py`.

**Natureza:** reapreciacao, nao rodada (mesmo precedente da apreciacao 10 em `estado.json`). Nao soma nem zera rodada limpa. Contador de rodadas fica em 12.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; so ataquei e gravei documentos. Nao toquei em `prototipo/biblioteca.py` nem nos testes.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` nao foi escrita. Juiz OK.
- **4 (ataque so vale com reproducao):** respeitada; cada item tem caso no script. Reproducao nao confirmada nao conta como falha.
- **5 (parada):** nao ha parada; ordem do dono "sem parada" mantida, nenhum papel propos parar.
- **6, 7 (credencial, assinatura):** respeitadas; nenhuma chamada paga, nenhuma chave vista.
- **8 (fusao so do dono):** respeitada; nao fundi nem aprovei.
- **9 (diario impede chamada repetida; acordar so com resultado da Muse):** sem mudanca no motor desde a 011.
- **10 (`allowed_bots`):** `.github/workflows/claude-ataca.yml` sem curinga, inalterado.

## 2. Objecoes do Gemini (`interpelacao-gemini-013.md`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Confirmada** (= E23, ja aberta como disputa 37) | `prototipo/biblioteca.py:175` e `prototipo/biblioteca.py:163` sem trava entre a leitura e a gravacao. M1a, com **50 processos reais** no mesmo instante, 3 repeticoes: **3 de 3** com mais de um `ok` (de 2 a 4 concessoes da mesma ficha), embora o disco guarde 1 emprestimo (a ultima escrita apaga as outras). A pergunta da objecao ("50 processos... sem perda silenciosa") esta respondida: ha perda silenciosa. Com 4 processos a dupla concessao pura e rara (0 de 8 na 012); com 50 aparece sempre. Excecao crua junto (M1b, E24): 18 a 40 de 150 processos. |
| O2 | **Nao confirmada na parte de memoria e disco; confirmada em duas partes colaterais** (E24) | M2a: `OSError 28` no `open` do `.tmp`: memoria e disco **identicos** (`prototipo/biblioteca.py:173` so troca a memoria depois do `os.replace`). M2b: `OSError 28` no meio do `json.dump`: memoria e disco identicos. Logo, "deixa a memoria inconsistente" **nao se confirma**. Confirmadas: M2a' (o `OSError` sai **crua**, `prototipo/biblioteca.py:170`, e o teste que a exige e `testes/test_biblioteca.py:86`) e M2b' (a objecao pede "nenhuma versao parcial deixada para tras": o `.tmp` parcial **sobra**, nao ha `try/finally` em `prototipo/biblioteca.py:169` a `:172`). O JSON definitivo nunca fica parcial por essa via. Ambas ja cobertas pela instrucao 2 do pacote atual (remover o temporario em qualquer falha), e agora com reproducao propria. |
| O3 | **Nao confirmada como falta de trava de leitura; confirmada como efeito do `.tmp` compartilhado** (E24) | M3a (controle, 1 escritor + 2 leitores, 12 s): ~5000 leituras, **0 falhas**, arquivo final valido: o definitivo so muda por `os.replace` atomico (`prototipo/biblioteca.py:172`), entao leitura sem trava nao ve meio-arquivo. M3b (4 escritores): 7 a 27 leituras viram `ErroBiblioteca` (leitor viu JSON truncado), 0 cruas: **o leitor faz o que a objecao pede** (rejeita sem excecao crua). A causa e o `.tmp` de nome fixo (`prototipo/biblioteca.py:169`): um `os.replace` promove arquivo que outro escritor ainda grava. O conserto e o da E24 (nome unico por gravacao); trava de leitura nao e necessaria. Linha citada pela objecao (`prototipo/biblioteca.py:147`) e o inicio de `_ler_disco`, que ja converte a falha em `ErroBiblioteca`. |
| O4 | **Nao confirmada** | M4: cinco entradas (`../fora.txt:1`, `../../../../etc/passwd:1`, `/etc/passwd:1`, symlink dentro da raiz apontando para fora, `sub/../../fora.txt:1`): **5 de 5 recusadas** por `evidencia fora da arvore`, e a recusa vem **antes** da checagem de existencia (`prototipo/biblioteca.py:277` resolve e `prototipo/biblioteca.py:278` confina, antes de `:280`). A premissa "se o parametro de raiz for manipulado externamente" e limite: a raiz e argumento do construtor (`prototipo/biblioteca.py:135`), de quem chama o modulo (M4b, informativo). |
| O5 | **Nao confirmada** | M5: `git clone` do HEAD em pasta nova, `python3 -I -m unittest discover -s testes`: **Ran 98 tests, saida 0**. A unica dependencia externa e a Sentinela fixada em `FUSION_SENTINELA` (no CI, `.github/workflows/ci.yml:31`, checkout proprio; aqui `sentinela/` e untracked). Vicios da objecao (M5b, informativo): a evidencia "RESULTADO DA MUSE: limites_declarados" nao e `arquivo:linha` (regra 2 do desenho); `testes/test_biblioteca.py:69` e a assinatura `def test_a_emprestimo_concorrente...`, nao uma afirmacao de que a suite rodou; `limites_declarados` do resultado 011 cita o 403 do fluxo, nao historico git ausente. O numero "98" confere, mas prova de execucao nao se pede a um container, o clone limpo acima ja a da. |

## 3. Ataque a construcao

Nada novo na construcao: os itens abaixo repetem E23 e E24 com intensidade maior e uma consequencia a mais, todos ja abertos (disputas 37 e 38) e ja no pacote em maos da Muse.

| Item | Veredito | Evidencia |
|---|---|---|
| M1a | **E23 confirmado** | 50 processos, 3 de 3 repeticoes com mais de um `ok`. |
| M1b | **E24 confirmado** | `prototipo/biblioteca.py:169`: `FileNotFoundError` crua, 18 a 40 de 150 processos. |
| M2a' | **E24 confirmado** | `prototipo/biblioteca.py:170`: `OSError` crua com `ENOSPC`. |
| M2b' | **E24 confirmado (consequencia nova)** | falha no meio da escrita deixa `b.json.tmp` parcial; sem `try/finally`. |
| M3b | **E24 confirmado (consequencia nova)** | leitores veem JSON truncado por `.tmp` compartilhado; o arquivo final se manteve valido nas duas execucoes que fiz, entao a corrupcao permanente do definitivo **nao** foi reproduzida; so a transitoria. |
| M2a, M2b, M3a, M4, M5 | NAO CONFIRMADO | ver secao 2. |
| E25 | Segue confirmado | L3 do ataque 012 (`prototipo/biblioteca.py:325` e `:334`), nao reexecutado nesta rodada alem da regressao abaixo. |

## 4. Testes e ataques executados

- Suite (`python3 -m unittest discover -s testes`, `FUSION_SENTINELA` apontado): **Ran 98 tests, OK**; o mesmo numero em clone limpo (M5).
- `rodada-002` a `rodada-011-claude-ataque.py`: **saida 0** em todos. `rodada-012-claude-ataque.py`: saida 1 (L1, L1b, L2, L2b, L3 confirmados, os mesmos da rodada anterior). `rodada-013-claude-ataque.py`: saida 1 (M1a, M1b, M2a', M2b', M3b confirmados, todos E23 ou E24).
- Juiz Sentinela (versao fixada `2.3`, `prototipo/juiz.py:14`): **OK**. Conjunto escondido: **limpo** (2 casos, 0 escapes).

## 5. Escapes

**Nenhum escape novo.** Os confirmados sao E23, E24 e E25, abertos na 012, sem mudanca de construcao e sem entrega da Muse. A classe de falha nao ganhou membro: M2b' e M3b sao consequencias da mesma causa de E24 (`.tmp` de nome fixo e gravacao sem limpeza), cobertas pelas instrucoes 2 e 4 do pacote em maos.

## 6. Veredito

**Reapreciacao, nao rodada. Construcao ainda nao limpa.** Rodadas limpas seguidas: **0 de 2**. Rodadas: 12. Nenhuma parada proposta. Nao esta pronto para o dono. O ciclo segue pelo pacote `rodada-012-corrigir-e23-a-e25`, com um complemento (instrucao 11) sobre o tamanho da prova de concorrencia.

## 7. Consenso

Claude: **diverge, com reproducao** (E23 a E25, ainda sem correcao). Muse: a declarar ao entregar o pacote. Disputa 42 aberta e fechada com a reproducao citada, dissenso do Gemini sobre O3, O4 e O5 preservado; 37, 38 e 39 seguem abertas; 41, 36, 27, 22, 16, 13 e 6 estacionadas.

## 8. Para o dono (nao e parada)

1. Segue pendente a regra 19 antiga (reapreciacao nao e rodada), apagada em `3576933`. Esta rodada pratica o precedente (como a apreciacao 10), sem decisao sua.
2. Deadlock de desenho da disputa 41 (`.github/workflows/claude-ataca.yml:100`) segue sem decisao; nao mexo no fluxo sem sua ordem.
3. O Gemini interpelou uma construcao parada: cada redisparo da vigia gera nova interpelacao sobre o mesmo codigo, enquanto a Muse nao entrega. Custo zero (faixa gratuita), mas o ruido cresce. Nao e parada.
