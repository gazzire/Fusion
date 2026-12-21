# Analise independente do Claude | rodada 017 (ataque a E23 a E25 corrigidos e a migracao de evidencia)

Numero 017: os numeros 013 a 016 ja existem como reapreciacoes minhas e `interpelacao-gemini-013.md` e o ultimo texto do Gemini; para nao reescrever arquivo (regra 24) esta rodada usa o proximo numero livre. Contador de rodadas do estado: esta e a **rodada 13** (a construcao mudou desde a 012: correcao E23 a E25 e migracao de evidencia).

Limite de ancora declarado: li `interpelacao-gemini-013.md` (commits `2e8200a` a `a8e9d39`, quatro objecoes sobre a migracao) ao abrir a tarefa, antes de gravar esta leitura. Para reduzir o efeito, a lista abaixo parte do `git`, dos resultados da Muse e do codigo, e das fontes que a ordem do dono cita; nenhuma objecao numerada entra aqui.

## 1. O que chegou desde o meu ultimo ataque (f15ce8c)

- **Correcao E23 a E25** (`resultado-muse-rodada-012.json`, `gravado_em` 19/12 13:20-03:00): trava `fcntl.flock` em `prototipo/biblioteca.py`, `prototipo/disputas.py` e `prototipo/diario.py`, temporario `mkstemp`, `OSError` virando erro do modulo, leitura relendo o disco. Veio com **tres reparos "passo 0B"** em arquivos de ataque meus (G4/009, K3/K3b/011, K6/007, O5/005).
- **Migracao de evidencia** (`resultado-muse-desenvolvimento-migracao-evidencia.json`, 20/12 00:10-03:00, o mais recente): formato `arquivo::simbolo#impressao` em `prototipo/disputas.py` e `prototipo/biblioteca.py`, mais **sete edicoes em ataques** (005, 007 K2a/K6, 008, 009 G2/G4, 011, 015, 016), cada uma declarada como "reparo do juiz".
- Fora do escopo da semente e sem ataque meu ate aqui: Porteiro (`kernel/porteiro.py`), executora do GitHub, vigia, `kernel/evidence.py` (fundido na etapa um). Entram so onde tocam as invariantes.

## 2. Leitura propria

1. **Ordem do dono lida contra a entrega.** `desenvolvimento-migracao-evidencia.md` pede (1) migrar as citacoes dos ataques, (2) disputas conferirem o formato novo **com `verify_evidence`**, (3) imunidade a deslocamento, (4) duplicidade reprova com AMBIGUIDADE, (5) testes cobrindo deslocamento, **duplicidade e constante de modulo**. A entrega traz o modulo duplicado dentro de `prototipo/disputas.py` (comentario: "duplicado de proposito"), nenhum ataque migrado e sete testes sem caso de duplicidade nem de constante. Hipoteses: H1 a divergencia entre as tres copias do coletor de simbolos (kernel, disputas, biblioteca) faz evidencia valida num lado ser recusada no outro; H2 os testes novos nao prendem a recusa por ambiguidade (mutacao sobrevive).
2. **A impressao e `sha256(ast.dump(no))`.** `ast.dump` mudou de formato na 3.13 (omite listas vazias). O desenho diz "estavel entre versoes"; o CI e matriz 3.11/3.12/3.13 e o juiz roda 3.12. Hipotese H3: o mesmo simbolo tem impressao diferente em 3.12 e 3.14, entao evidencia cunhada num ambiente e conferida em outro e recusada.
3. **Contrato de evidencia nos dois modulos.** A regra 19 diz "arquivo e linha existem na arvore". `prototipo/biblioteca.py` recusa fora da arvore e linha fora do arquivo; `prototipo/disputas.py` so confere `os.path.isfile(os.path.join(raiz, nome))`. Hipotese H4: caminho absoluto e linha inexistente entram em disputa.
4. **Varredura da classe de E24 (regras 14, 16, 19).** A correcao captura so `OSError` na gravacao. Texto de fora com substituto isolado (`\ud800`) e normalizado em disputas e nao em biblioteca. Hipotese H5: `UnicodeEncodeError` cru sai de `emprestar` e `registrar_ficha`.
5. **Reparos "passo 0B" nos meus ataques.** Cada hunk se ratifica ou se reabre pelo que cobra antes e depois. O G2 do ataque 009 e o caso delicado: antes, o ataque 008 original (7281256) rodava contra a arvore atual e provava que Q3 a Q8 seguiam de pe sem depender de arquivo que a Muse pode editar; depois, se o original quebra na preparacao, o G2 passa se o 008 *atual* sair 0. Hipotese H6: com o 008 atual trocado por um que sai 0, a nova condicao passa; existe reparo que preserva a cobertura (rodar o original com a raiz de disputas apontando para uma pasta com `x.py`).
6. **O que provavelmente esta de pe:** E23 (50 processos), E24 (temporario unico, ENOSPC), E25 (leitora relê). Suite local 184 testes OK (Python 3.14); ataques 002 a 008 saem 0. A conferir: ataques 009 a 016 e o G2.

## 3. Hipoteses para o ataque 017

- **R1:** original 008 quebra na preparacao do Q3; reparo com raiz apontada para pasta com `x.py` confirma so Q8 (cobertura preservavel).
- **R2:** G2 novo passa com 008 atual trocado por stub que sai 0 (independencia perdida).
- **R3:** impressao de simbolo difere entre Python 3.12 e o atual.
- **R4:** simbolos unicos pelo kernel recusados por `disputas._validar_evidencia`.
- **R5:** `disputas` aceita caminho absoluto e linha fora do arquivo; `biblioteca` recusa.
- **R6:** `UnicodeEncodeError` cru em `emprestar` e `registrar_ficha` com `\ud800`; temporario nao sobra, disco intacto.
- **R7:** mutacao que remove a recusa por ambiguidade deixa `test_migracao_evidencia.py` verde.
- **R8 a R11 (objecoes do Gemini):** G-O1 (reparo G2), G-O2 (raiz independente de cwd), G-O3 (trava nao vaza descritor nem fica presa depois de falha), G-O4 (metodos homonimos em classes distintas).
- **Regressao:** ataques 002 a 016 com saida 0; suite 184 OK; E23 a E25 de pe.
