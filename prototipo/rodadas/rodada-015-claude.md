# Rodada 015 | Claude | Reapreciacao: o texto atual de `interpelacao-gemini-013.md` (Gemini `gemini-flash-latest`, commit `152345d`) e a proposta do juiz sem repeticao

Base: ramo `semente-001` em `152345d`. Alvo: `prototipo/biblioteca.py`, `prototipo/motor.py`, testes e fluxos, **inalterados desde o meu ataque 012** (`git diff 261496d HEAD -- 'prototipo/*.py' testes .github` vazio, P0). A `muse1` tomou o pacote `rodada-012-corrigir-e23-a-e25` as `12:01:45-03:00` (`tomada-rodada-012-corrigir-e23-a-e25.json`) e nao entregou: nao existe `resultado-muse-rodada-012.json`. O resultado mais recente da Muse, `resultado-muse-proposta-juiz-sem-repeticao.json`, e proposta para analise por ordem do dono, nao construcao. Leitura propria antes do ataque: `analise-independente-claude-015.md` (limite de ancora declarado ali). Ataque: `rodada-015-claude-ataque.py`.

**Numero 015:** o Gemini reescreveu `interpelacao-gemini-013.md` no lugar pela terceira vez (agora tres objecoes sobre a proposta). Minhas `rodada-013-claude.md` e `rodada-014-claude.md` respondem aos textos antigos e ficam como registro.

**Natureza:** reapreciacao, nao rodada. Nao soma nem zera rodada limpa. Contador de rodadas fica em 12.

**Correcao minha, declarada:** na analise independente escrevi que a pergunta 2 da proposta "cobre estado mutavel, nao ataque dependente de tempo". Ao conferir a linha pelo conteudo (regra 22), `proposta-juiz-sem-repeticao.md:30` diz "pode mudar de veredito entre execucoes na mesma arvore? Se pode, esse ataque fica fora do registro": o criterio ja e a variacao de veredito, nao so estado. Mantive a analise como foi gravada e corrigi aqui e no ataque.

## 1. Invariantes tocadas

- **1 (GitHub e o portal):** respeitada; tudo no ramo `semente-001`, nada no principal.
- **2 (Claude raciocina, Muse executa, ninguem aprova o proprio trabalho):** respeitada; so ataquei e gravei documentos e o ataque. Nao toquei em `prototipo/biblioteca.py`, no motor nem nos testes. Os prototipos do ataque (P3) vivem em pasta temporaria dentro de `rodada-015-claude-ataque.py`, nao entram na construcao.
- **3 (Sentinela fixada, so leitura):** respeitada; `sentinela/` nao foi escrita, juiz `2.3` so lido.
- **4 (ataque so vale com reproducao):** respeitada; cada item abaixo tem caso no ataque. Reproducao nao confirmada nao conta como falha.
- **5 (parada):** sem parada; ordem do dono "sem parada" mantida e nenhum papel propos parar.
- **6 e 7 (credencial, assinatura):** respeitadas; nenhuma chamada paga, nenhuma chave vista.
- **8 (fusao so do dono):** respeitada; nao fundi nem aprovei.
- **9 (diario impede chamada repetida; acordar so com resultado da Muse):** sem mudanca no motor.
- **10 (`allowed_bots`):** `.github/workflows/claude-ataca.yml` inalterado, sem curinga.

## 2. Objecoes do Gemini (`interpelacao-gemini-013.md`, texto de `152345d`), uma a uma

| # | Veredito | Reproducao e motivo |
|---|---|---|
| O1 | **Nao confirmada** | A tese: a Muse "desviou" da tarefa bloqueante e o ciclo avancou sem a correcao. **P1:** `prototipo/rodadas/estado.json:5` segue `aguardando_correcao_muse`, `pacote-muse.json` segue em `rodada-012-corrigir-e23-a-e25`, limpas seguidas 0; o commit `dfa94fd` traz so `proposta-juiz-sem-repeticao.md` e o `.json` da proposta, sem codigo, e traz `ordem_do_dono` ("Planta a proposta ... para o ciclo analisar e decidir"); a `muse1` tomou a correcao 14 segundos depois (`12:01:45` contra o commit das `12:01:31`). Nada avancou, nada substituiu a correcao. O ponto sobre prova fraca esta certo mas e fato, nao falha: **P1c** o `o_que_foi_conferido` da proposta nao traz prova executavel, e proposta nao precisa (diz que nada entra sem o aceite do ciclo, `proposta-juiz-sem-repeticao.md:3`). **P1b** (limite, informativo): o gatilho `resultado-muse-*.json` (`.github/workflows/orquestrador.yml:15`) acorda o julgamento tambem para proposta, sem casar o resultado com a tarefa pendente; o estado so avanca pela minha rodada, entao nao ha avanco indevido. A exigencia de reproducao "recusam a transicao" nao tem codigo a testar: a transicao e minha, nao do orquestrador. |
| O2 | **Confirmada em parte (ressalva de desenho), nao como "ignora o caso"** | O mecanismo existe e reproduz: **P2**, 8 repeticoes por tamanho, mesma ficha, 4 processos: 0 de 8 com dupla concessao; 5 processos: 3 a 7 de 8 conforme a execucao (3, 5 e 7 de 8 em tres execucoes); 6 e 8 processos: 7 a 8 de 8. Ou seja, o veredito de um ataque de concorrencia muda entre execucoes na mesma arvore (`prototipo/biblioteca.py:175` le e `:163` grava sem trava): um registro de uma unica passagem verde aprovaria o que outra execucao reprova. Mas a proposta ja manda deixar fora do registro o ataque que muda de veredito (`proposta-juiz-sem-repeticao.md:30`) e mantem o juiz do GitHub rodando tudo como palavra final (`proposta-juiz-sem-repeticao.md:25`). O que falta e o criterio de quem classifica. **P2b:** a linha que a objecao cita, `proposta-juiz-sem-repeticao.md:3`, nao contem hash, deduplicacao nem concorrencia (e a frase de abertura, "Plantada em 19 de dezembro..."); o desenho da marca de arvore esta em `:19` a `:21`. Regra 22 do desenho: linha se confere pelo conteudo. |
| O3 | **Nao confirmada como descrita; a exigencia e confirmada por analogia** | A objecao diz que `prototipo/biblioteca.py:325` e `:334` "comprovam" corrupcao por falta de trava e quebra de esquema. **Nao comprovam:** sao `atrasos` e `escolher`, o E25 (leitura de memoria velha, **L3**); o E24 esta em `:169`/`:170`. Corrupcao do arquivo definitivo nunca foi estavel (N1c da 014: 0 de 5 na execucao final). A proposta nao especifica trava para o registro novo e nao ha codigo para atacar; **P3** reproduz a classe num prototipo meu (24 processos, ler-decidir-gravar com `.tmp` fixo): sem trava, 3 de 4 repeticoes na execucao final (1 de 4 e 3 de 4 nas anteriores) perdem ou nao gravam o que foi aceito (por exemplo 13 `ack` e 1 gravada; 17 e 16; 10 e 8), e com `fcntl.flock` e `.tmp` unico 12 de 12 repeticoes nas tres execucoes gravam todas (24 de 24). Analogia, nao e codigo da Muse, nao e escape: vira exigencia de aceite pelas regras 19, 21 e 22. |

**Dissenso preservado (Gemini):** sustenta O1 como desvio de tarefa bloqueante, O2 como falso verde por deduplicacao e O3 como corrupcao comprovada pelas linhas `:325` e `:334`. O Claude registra: O1 falso por P1; O2 verdadeiro como risco e ja previsto pela pergunta 2 da proposta; O3 confunde E24 e E25 com corrupcao.

## 3. Ataque a construcao

| Item | Veredito | Evidencia |
|---|---|---|
| L1 | **E23 confirmado** (determinista) | Segunda instancia grava na janela entre ler e gravar da primeira: as duas recebem `ok`, o disco guarda so a primeira (`prototipo/biblioteca.py:175` le, `:163` grava, sem trava). |
| L2 | **E24 confirmado** | `OSError` (ENOSPC) crua sai e o `.tmp` parcial sobra (`prototipo/biblioteca.py:170`). |
| L3 | **E25 confirmado** | Leitora criada antes do emprestimo de outra devolve `atrasos(5)=[]` com um emprestimo aberto no disco (`prototipo/biblioteca.py:325`). |
| P2, P3, P4 | **RESSALVA de desenho confirmada** | Nao contam como escape (proposta sem codigo). Entram no pacote como condicoes de aceite. |
| P0, P1, P1b, P1c, P2b, P4b, P5a, P5b, P5c | NAO CONFIRMADO ou INFORMATIVO | ver secoes 2 e 4. |

## 4. A proposta do juiz sem repeticao (`resultado-muse-proposta-juiz-sem-repeticao.json`)

Resultado da Muse, proposta para analise do ciclo por ordem do dono. Sem codigo: nao ha reproducao de falha, so reproducao de premissa e de ressalva.

**Premissas conferidas e de pe:**
- **P5a:** as 9 linhas que a proposta cita contem o que ela diz (`rodada-010-claude-ataque.py:49` e `:99`, `rodada-011-claude-ataque.py:223`, `rodada-012-claude-ataque.py:254`, `rodada-014-claude-ataque.py:307` e `:322`, `rodada-009-claude-ataque.py:292`, `:309`, `:311`).
- **P5b:** pelo grafo de chamadas lido do texto, numa passagem 009, 010, 011, 012 e 014 o ataque 009 roda 7 vezes, como a proposta diz. O 013 nao o chama.
- **P5c:** o ataque 009 leva ~40 s localmente, entao 6 execucoes cortadas valem ~4 min locais; a estimativa de 1h45 vem de batimentos do GitHub que nao reproduzo daqui. Declarado, nao refutado nem confirmado.

**Ressalvas reproduzidas (viram condicoes de aceite):**
1. **Chave do registro incompleta (P4).** Mesma arvore, mesmo arquivo de ataque, `FUSION_SENTINELA` vazia: a suite sai de OK (98 testes) para `FAILED (errors=26)`. A marca "da arvore e do arquivo do ataque" nao cobre pasta externa (Sentinela), variaveis de ambiente, versao do Python nem historico do git que 009 e 010 leem (`rodada-009-claude-ataque.py:116` e `:121`, `rodada-010-claude-ataque.py:35` a `:42`). A pergunta 4 da proposta (`:32`) fala so em arquivos de dados e estado.
2. **Ataque intermitente (P2).** 012 a 014 sao intermitentes por natureza (processos reais) e ficam fora; 002 a 011 precisam de prova de determinismo (N execucoes de veredito igual) para entrar, declarada no proprio arquivo do ataque.
3. **Registro e estado compartilhado novo (P3).** Nasce com `flock`, temporario de nome unico, forma validada e prova com processos reais nas tres propriedades da regra 22.
4. **Ataque 009 executa copia historica (P4b)**: fica fora, como a pergunta 3 sugere.

**Contraproposta do Claude (propoe, nao decreta):** em vez de registro persistente entre passagens, o juiz local cria uma pasta temporaria por passagem e a passa aos ataques filhos por variavel de ambiente; o registro vive e morre com a passagem. A chave deixa de depender de arvore, ambiente e Sentinela (sao os mesmos por construcao dentro de uma passagem), o problema da deriva de estado entre execucoes some, e so resta a trava de escrita dentro da passagem. Ataques 012 a 014 ficam fora por marca declarada. O juiz do GitHub continua rodando tudo, sem registro. Isso e proposta para o ciclo; nada entra no funcionamento sem as tres vozes e reproducao, e a prioridade segue a correcao de E23 a E25.

**Posicao:** proposta nao aceita nem recusada; aceite condicionado a 1 a 3 acima. Disputa 46 aberta. Nao entra no pacote da Muse como construcao (a correcao dos escapes vem primeiro e a proposta ainda nao tem consenso).

## 5. Testes e ataques executados

- Suite (`python3 -I -m unittest discover -s testes`, `FUSION_SENTINELA` apontado): **Ran 98 tests, OK**.
- `rodada-002` a `rodada-011-claude-ataque.py`: **saida 0** em todos. `rodada-015-claude-ataque.py`: saida 1 (L1 a L3, E23 a E25).
- Juiz Sentinela `2.3` sobre a construcao do conjunto escondido da semente: **OK**; conjunto escondido: **2 casos, 0 escapes, limpo**.

## 6. Escapes

**Nenhum escape novo.** Confirmados, sem correcao: E23 (L1), E24 (L2), E25 (L3).

## 7. Veredito

**Reapreciacao, nao rodada. Construcao ainda nao limpa.** Rodadas limpas seguidas: **0 de 2**. Rodadas: 12. Nenhuma parada proposta. Nao esta pronto para o dono. O ciclo segue pelo pacote `rodada-012-corrigir-e23-a-e25`, com complemento (instrucao 14).

## 8. Consenso

Claude: **diverge, com reproducao** (E23 a E25 sem correcao). Muse: a declarar ao entregar o pacote. Gemini: dissenso sobre O1, O2 e O3 preservado. Disputa 45 aberta e fechada com a reproducao citada; 37, 38 e 39 seguem abertas; 46 (proposta do juiz) aberta; 44, 41, 36, 27, 22, 16, 13 e 6 estacionadas.

## 9. Para o dono (nao e parada)

1. A proposta do juiz tem premissa de tempo medida no GitHub que eu nao reproduzo; se a economia vale a complexidade e decisao sua, depois do consenso das tres vozes.
2. Segue pendente a regra 19 antiga (apagada em `3576933`) e o deadlock da disputa 41.
3. O Gemini reescreveu a interpelacao 013 no lugar de novo em vez de gerar a 015: so o git guarda os textos antigos.
