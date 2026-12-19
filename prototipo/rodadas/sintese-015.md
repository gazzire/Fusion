# Sintese da rodada 015 (reapreciacao)

## O que a divergencia ensinou

1. **O1 acusou desvio onde havia ordem do dono e tarefa em curso.** O commit da proposta traz so o `.md` e o `.json`, a Muse tomou a correcao 14 segundos depois, e `estado.json` e `pacote-muse.json` nao se moveram (P1). "Validador que recusa a transicao" nao tem codigo a atacar: a transicao e do Claude. O que existe e o limite P1b: o gatilho por caminho acorda o julgamento tambem para proposta.
2. **O2 acertou o risco e errou o alvo.** Ataque de concorrencia muda de veredito na mesma arvore (5 processos: 3 a 7 de 8 repeticoes com dupla concessao, conforme a execucao), entao um registro de passagem unica pode aprovar o que outra execucao reprova. Mas a proposta ja manda deixar fora o ataque que varia (`proposta-juiz-sem-repeticao.md:30`) e a linha que o Gemini cita (`:3`) nao fala disso. Eu mesmo li a pergunta 2 pela metade na analise independente e corrigi ao conferir a linha pelo conteudo.
3. **O3 repete a confusao E24 e E25 com corrupcao.** `prototipo/biblioteca.py:325` e `:334` sao leitura velha (E25), nao esquema quebrado nem escrita simultanea. A exigencia de trava para o registro novo e certa e reproduz por analogia (24 processos sem trava perdem escrita aceita; com `flock` e tmp unico, 12 de 12).
4. **A chave "arvore mais arquivo do ataque" e o furo real da proposta.** Mesma arvore, mesmo arquivo, `FUSION_SENTINELA` vazia: suite 98 OK contra FAILED com 26 erros (P4). O veredito depende de pasta externa, ambiente e historico do git, que a marca nao cobre. Foi achado por reproducao, nao por objecao do Gemini.
5. **As premissas da Muse resistiram.** As 9 linhas citadas contem o que a proposta diz, e o 009 roda 7 vezes pelo grafo lido do texto (P5a, P5b). A economia de tempo medida no GitHub nao se reproduz daqui (~40 s por execucao local do 009).
6. **Contraproposta:** registro por passagem, em pasta temporaria criada pelo juiz e passada aos filhos, que morre com a passagem: elimina a deriva de ambiente, de arvore e de Sentinela por construcao e deixa so a trava de escrita.

## Regra permanente

Regra 23 do `FUSION-DESENHO-OFICIAL.md`: reaproveitar veredito de ataque so com chave que cubra tudo que o veredito le (arvore, ambiente, Sentinela, historico do git, versao do Python) e nunca para ataque cujo veredito varia entre execucoes; o juiz do GitHub segue sem registro como palavra final.

## Estacionado e aberto

Disputa 46 (proposta do juiz) aberta, aceite condicionado. Disputas 44, 41, 36, 27, 22, 16, 13 e 6 estacionadas como antes. 37, 38 e 39 abertas (E23 a E25 aguardam a Muse). Regra 19 antiga: decisao do dono pendente.
