# Analise independente | Claude | rodada 023

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-019.md`, a mais recente). Limite de ancora declarado: li o texto do Gemini junto com os demais arquivos da lista; a leitura abaixo parte da arvore, do git, do estado e do resultado da Governanta, e nao usa nenhuma das quatro objecoes como premissa.

## O que existe

- Nao ha resultado da Muse nesta rodada. O mais recente e `resultado-governanta-rodada-023-provas-e51-e52-com-contrato-de-api-so-arquivos-novos.json` (`governanta: governanta-github`, `testes_ok: false`, `construido: []`, gravado 21:12 UTC de 21/12). O arquivo `resultado-muse-rodada-023-...json` nao existe.
- Esse resultado nasceu no commit `c873e6b` (21:34 UTC). O `governanta.yml` desse commit nao instalava `anti-surto` nem `conexao-viva`; o dono instalou os dois em `7448338` (18:58 -03). Sem os portoes a suite do HEAD tem 11 falhas e 2 erros em 773 testes; o resultado traz `failures=11`. Hipotese: as 11 falhas sao ambiente do fluxo, nao regressao.
- `saida_testes` foi cortada em 1000 caracteres; os 28 erros nao se enumeram. A contagem 776 e 773 mais 3 testes dos arquivos descartados. A diferenca de 26 erros nao tem explicacao na evidencia que o ramo guarda.
- `plano.testes_aceitacao` do resultado lista `test_aceitacao_E51`, `E52` e `E53`, mas o contrato do pacote 023 nomeia so dois testes. `prototipo/governanta_github.py::pacote_de_engenharia` deriva `fugas` de `dados.escapes`, e o pacote 023 declara tres escapes (E51, E52, E53). Hipotese: o plano pede um teste que as instrucoes proibiram, e a origem e o proprio pacote do Claude.

## Leitura propria

1. **O pacote 023 e incoerente.** `instrucoes` pede dois testes; `dados.escapes` gera tres no plano; `montar_mensagens` manda os dois ao modelo, mais o trecho do plano que ordena "inclua os testes de aceitacao nomeados". Regra 29 (o pacote e o executor falam o mesmo formato) aplicada ao conteudo: o que o pacote diz e o que o plano exige tem de coincidir.
2. **A reprovacao do 023 tem causa dupla**: ambiente do fluxo (portoes ausentes na hora da construcao, ja corrigido pelo dono) e o pacote incoerente. Nao consigo atribuir os 26 erros extras; declaro como nao reproduzivel, nao como falha.
3. **E51 e E52 seguem no codigo**, pela leitura de `pacote_de_engenharia` (le so `escapes` e `plano`) e de `interpretar_resposta` (escopo vem do plano). A correcao e do dono (regra 27).
4. **A barreira funcionou** (`construido` vazio, arquivos ausentes da arvore).
5. **Nao ha construcao da Muse para atacar.** Esta rodada ataca o pacote e o fluxo; a contagem de rodada segue a regra do estado (arvore mudou por mao do dono: `7448338`, `aa7d055`).

## O que eu atacaria

E51 e E52 com pacote sintetico no formato antigo (regra 30c); o plano do pacote 023 contra o contrato dele; a suite com os portoes; o `governanta.yml` do commit que gerou o resultado contra o do HEAD; as citacoes de cada objecao do Gemini pelo que a linha contem.

## Atualizacao depois de integrar o remoto (gravada apos a analise acima, sem ancora nas objecoes)

O push foi recusado: o remoto trazia `410b49d` (E51, E52 e E53 corrigidos com prova) e `fe59c61`. A leitura acima, feita sobre `aa7d055`, deixa de valer para E51 e E52. Nova leitura propria: a suite do HEAD tem uma falha (`test_pacote_real_da_rodada_021_gera_plano`), que le o pacote vigente; a correcao do dono ainda nao foi atacada e deve ser, com variacoes de campo desconhecido e de caminho. Hipoteses: campo desconhecido em `tarefas[]` passa; caminho nao normalizado no plano quebra `planejar`.
