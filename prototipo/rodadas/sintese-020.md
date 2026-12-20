# Sintese da rodada 020 (rodada 16 do contador)

## O que a divergencia ensinou

1. **Reverter pelo PR repete o erro de reverter por commit.** O PR 22 desfez `5ef29b0` e devolveu `bb61916`, a mesma tentativa reprovada que a regra 26 ja tinha apanhado. A base se restaura por hash (`git checkout 0e38263 -- <arquivos>`), nao por "o commit anterior". O comando se verifica num worktree antes de entrar no pacote; o meu da 019 morreu no HEAD novo (E46) porque o chao mudou depois que o escrevi.
2. **A porta da executora fecha por texto e abre por caminho.** `validar_caminhos` compara `startswith` no texto cru; `./kernel/porteiro.py` passa e a executora regrava o Porteiro e o estado do ciclo (E47). Lista de proibidos perde para lista de permitidos: o `escopo_positivo` do pacote tem que ser o filtro (E48).
3. **O que identifica a tarefa nao pode vir de quem esta sendo conferido.** O resultado grava a `tarefa` do modelo e o Cao de Guarda fecha a pendencia pelo nome do arquivo (E49). Nao ha portao que leia `testes_ok`.
4. **"Mais recente" por campo autodeclarado erra.** O Gemini fez tres objecoes sobre um documento do dono porque o seletor ordena por `gravado_em` escrito dentro do arquivo, e a entrega da executora nao o traz (E50). A objecao partiu de premissa que a ferramenta induziu; por isso e a ferramenta que se corrige, nao so a resposta.
5. **Objecoes do Gemini (016):** as tres tem premissa de fato falsa (arquivo errado), mas apontam propriedades que existem (tarefa nao conferida, base nao restaurada, `testes_ok` sem portao). Conferir o arquivo pelo que o seletor devolveu, regra 22.
6. **Hipotese minha descartada:** `.github/workflows/` regravado de ponta a ponta. O GitHub costuma recusar o `git push` de fluxo com `GITHUB_TOKEN`, mas nao reproduzi; so afirmei o que reproduzi.

## Regra permanente

Regra 28 do `FUSION-DESENHO-OFICIAL.md`: filtro de caminho por normalizacao e escopo positivo; `tarefa` e `gravado_em` gravados por quem grava, a pendencia fecha lendo o conteudo; seletor de "mais recente" pelo git; pre-condicao do dono verificada em worktree e restauracao por hash.

## Estacionado e aberto

Disputas 73 a 78 (E45 a E50) abertas; 79 fechada (Gemini 016, dissenso preservado); 80 estacionada (validador de resultado como portao do juiz, decisao do dono). 65 e 66 (E39, E40) fechadas porque a construcao que as causou foi revertida. Seguem abertas 49 a 53 (E26 a E30), 56 a 60 (E32 a E36), 63, 64, 67 a 70 (E37, E38, E41 a E44: sem objeto no HEAD novo, reconferir quando a Muse reentregar; E43 continua valendo). Fora do escopo: ligar o escopo positivo ao Porteiro, aposentar `arquivo:linha`.
