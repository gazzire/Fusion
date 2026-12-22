# Analise independente | Claude | rodada 025

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-021.md`, registrada em `d6803f2`). Limite de ancora declarado: li o texto do Gemini na mesma leva dos demais arquivos; a leitura abaixo parte da arvore, do git, do pacote 025 e do resultado da Governanta, e nenhuma das quatro objecoes entra como premissa.

## O que existe

- Entrega: `resultado-governanta-rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos.json` (commit `8334174`). O resultado e da Governanta, nao da Muse; nao existe `resultado-muse-rodada-025-...`.
- `testes_ok: false`, `construido: []`, `testes: "construcao rapida reprovada"`. `tarefa` igual a do pacote.
- Os dois arquivos pedidos (`provas/aceitacao_e56_e57_v2.py`, `testes/test_aceitacao_e56_e57_v2.py`) NAO existem na arvore. Nada de codigo foi entregue; o commit traz so o resultado, o ponto de salvamento, o orcamento e o registro do Porteiro.
- Codigo desde `9a03786` (arvore do dono atacada na 024): inalterado. Mudaram so `FUSION-DESENHO-OFICIAL.md`, `README.md`, imagens e arquivos de `prototipo/rodadas/`.
- Tempo: `saude` 21 s, `construcao_rapida` 600,007 s, sem `testes:juncao`. O teto de 600 s e o `chamada_modelo_s` do `OrcamentoEtapa` (`governanta_github.py:770`).
- Custo: 1 registro medido, do arquivo de teste (11997 fichas). A prova v2 nao tem registro: nenhuma chamada dela voltou com conteudo.
- Mensagem de falha: `Nenhum modelo saudavel respondeu: openrouter-livre: nenhum modelo respondeu: openrouter-livre: conteudo vazio; timeout apos 600.00s; pendentes: provas/aceitacao_e56_e57_v2.py`.

## Leitura propria

1. **Nao ha construcao para atacar.** Escopo, tarefa e suite nao se aplicam: nenhum arquivo entrou na arvore. Sem escape novo de codigo possivel; a rodada nao e limpa nem suja pela construcao, e simplesmente nao aconteceu. O conjunto escondido nao tem o que rodar.
2. **A falha e de infraestrutura do provedor, nao do pacote.** O pacote passou por `planejar` (aprovado) e coube nos 8000 caracteres. O que quebrou foi a corrida de modelos (`governanta_rodada_rapida.py::chamar_primeiro_saudavel`) para o arquivo da prova.
3. **A mensagem diz mais que "um modelo".** O trecho `openrouter-livre: ... conteudo vazio` e o erro de um futuro que terminou; o trecho `timeout apos 600.00s` so e escrito quando ha futuro ainda pendente. Logo a corrida tinha pelo menos dois modelos saudaveis: um devolveu corpo vazio e outro nao respondeu em 600 s. A mensagem nao nomeia o que travou (limite de diagnostico). A hipotese "tentativa unica sem fallback" nao bate com o codigo; a verificar.
4. **O teste foi gravado e guardado.** `ponto-rodada-025-....json` traz `rapido` com o conteudo de `testes/test_aceitacao_e56_e57_v2.py`; o `custo_medido` das 5781 fichas de saida e dele. O arquivo nao foi "descartado em silencio": ficou no ponto para retomada. A verificar contra o ponto.
5. **Armadilha de retentativa.** `governanta_github.py::main` sai com "resultado ja existe ... nada a construir" quando ha resultado do mesmo nome de tarefa, inclusive com `testes_ok` falso. Se for isso, repetir o pacote 025 com o mesmo nome nao constroi nada: uma falha de provedor vira trava permanente do nome. A reproduzir. Se confirmar, o pacote seguinte precisa de nome novo (regras 24, 26 e 28).
6. **`ponto.concluir()` roda mesmo na falha** (`concluido: true`, `pendente: null` no ponto de uma construcao reprovada). Rotulo enganoso; efeito so se alguem ler o ponto como sucesso. A reproduzir.
7. **O texto inteiro do pacote vira a lacuna.** `engenharia_plano.py:197` poe `pacote["problema"]` em `lacunas` quando nenhuma ficha da biblioteca cobre. E desenho, nao decomposicao; mas copia as instrucoes uma segunda vez no plano que `montar_mensagens` envia ao modelo. A medir (efeito no tamanho do prompt).
8. **Disputas 93 e 94 (E58, E59)** seguem abertas: a prova v2 e o teste v2 nao existem, entao nada fecha nem refuta. E58 (conferencia de `construido` no fluxo) e do dono.

## O que eu atacaria

Reproduzir com transporte simulado: (a) corrida com um modelo de corpo vazio e outro pendurado, para obter a mesma mensagem, e a mesma corrida com um terceiro saudavel, para ver o fallback funcionar; (b) `main` numa arvore temporaria com resultado reprovado do mesmo nome; (c) `planejar` com pacote de varios arquivos, para ver o que `lacunas` e `arquivos` trazem; (d) tamanho do prompt com e sem a lacuna; (e) importacoes do que a prova v2 pede (so biblioteca padrao); (f) o ponto gravado. Conferir tambem cada simbolo e arquivo que o Gemini cita contra a arvore (regra 30d).
