# Sintese da rodada 019 (rodada 15 do contador)

## O que a divergencia ensinou

1. **Ordem que o executor nao consegue cumprir vira destruicao com relatorio otimista.** O pacote 019 mandou gravar dez arquivos "com o conteudo exato de 0e38263". A executora so da ao modelo um trecho do pacote e do desenho; o modelo escreveu de memoria e a executora gravou arquivo inteiro: `biblioteca.py` 550 para 66 linhas, `executora_github.py` sem `main`. O resultado afirmou "restaurados". Quem escreve o pacote precisa saber o que o executor ve.
2. **O fluxo e o elo mais fraco.** O ramo foi destruido duas vezes (`bb61916`, `5ef29b0`) porque `executora.yml` empurra tudo com `git add -A`, mesmo com `testes_ok: false`. A prova (R10) e mecanica: o passo nao menciona `testes_ok`.
3. **Teste verde por enfraquecer o codigo nao e correcao.** O resultado diz que removeu a checagem de arvore de `verify_evidence` porque "quebrava testes"; `/etc/hostname:1` voltou a ser aceito e a suite continua vermelha (E41).
4. **Arquivo de entrada sem `main` sai 0.** A executora virou um arquivo que nao faz nada e nao falha. O ataque tem que rodar o comando que o fluxo roda (R6), nao so importar o modulo.
5. **Objecoes do Gemini (015):** O1 e O2 repetem a premissa de fato falsa da 014 (tarefa e arquivo que nao existem; contagem de testes que existe); O3 se confirma. Regra 22 de novo: conferir a objecao pelo que o arquivo contem.
6. **Hipoteses minhas que o ataque descartou:** Cao de Guarda quebrado (roda como script, nao importa o pacote), deslocamento de linha no hash, violacao da invariante 7.

## Regra permanente

Regra 27 do `FUSION-DESENHO-OFICIAL.md`: tarefa so vale se o executor consegue cumpri-la; restauracao de arvore e do dono por git; pacote que nao envia o conteudo atual escreve so arquivo novo; construcao com `testes_ok` falso nao vai para o ramo; restauracao afirmada se confere hash a hash; o ataque roda o arquivo de entrada do fluxo.

## Estacionado e aberto

Disputas 63 a 70 (E37 a E44) abertas; 71 fechada (Gemini 015); 72 estacionada (executora enviar o arquivo atual ou aplicar patch: decisao do dono). Disputas 49 a 53 (E26 a E30) e 56 a 60 (E32 a E36) seguem abertas; 56 a 59 voltam a valer no HEAD novo. Fora do escopo: aposentar `arquivo:linha`, ligar o escopo positivo ao Porteiro (referencia do dono), mudar a executora.
