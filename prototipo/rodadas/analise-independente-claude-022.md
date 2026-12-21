# Analise independente | Claude | rodada 022

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-018.md`, a mais recente). Limite de ancora declarado: abri o texto do Gemini junto com os demais arquivos da lista de leitura; a leitura abaixo parte da arvore, do git, do estado e do resultado da Governanta, e nao usa nenhuma das tres objecoes como premissa.

## O que existe

- Nao ha resultado da Muse. O resultado mais recente e `resultado-governanta-rodada-022-provas-de-aceitacao-e51-e52-so-arquivos-novos.json` (`governanta: governanta-github`, `testes_ok: false`, `construido: []`). A construcao paralela foi reprovada e a barreira descartou os arquivos: `provas/aceitacao_e51_e52.py` e `testes/test_aceitacao_e51_e52.py` nao existem na arvore.
- A arvore mudou muito por mao do dono desde a rodada 021 (`5c5fdda` a `0b74e04`, 95 arquivos): `construir_em_paralelo`, ponto de salvamento, medidor de custo, motor de conducao, portoes `anti-surto` e `conexao-viva`, exportacao da ata. `prototipo/executora_github.py` deixou de existir.
- A suite do HEAD roda 773 testes. Sem os dois portoes publicados instalados, 13 falham (11 FAIL, 2 ERROR); com `anti-surto==1.0.0` e `conexao-viva==1.0.0` (declarados em `pyproject.toml`), 773 OK. E problema de ambiente, nao de codigo.
- `prototipo/governanta_github.py::pacote_de_engenharia` e `main` nao mudaram no ponto que importa: o escopo aplicado vem de `engenharia_plano.escopo_do_plano(plano)` e `construir(..., usar_paralelo=True)` nao recebe `dados.escopo_positivo`.

## Leitura propria

1. **E51 e E52 seguem abertos.** O pacote atual (022) ja esta no formato que a Governanta le, entao o ataque da 021 sobre o arquivo real do ramo deixa de ver E51; o defeito (campo desconhecido some em silencio, sem nome) continua no codigo e precisa de reproducao com um pacote no formato antigo.
2. **A falha da 022 nao e so da Governanta.** O pacote pediu uma prova que importa `planejar`, `interpretar_resposta` e `pacote_de_engenharia` por `python3 -I -c`. `montar_mensagens` manda ao modelo o pacote (8000 caracteres), o estado e um trecho do desenho, mais o plano; nunca o codigo de `governanta_github.py`. A tarefa pedia assinaturas que o executor nao ve. E a regra 27 aplicada ao meu proprio pacote: tarefa so vale se quem executa consegue cumpri-la. Hipotese a reproduzir: o texto enviado ao modelo nao contem nenhuma das tres assinaturas.
3. **A barreira funcionou.** Construcao com `testes_ok` falso nao chegou ao ramo (regra 27c).
4. **O ciclo esta parado por desenho:** estado `aguardando_correcao_muse` com correcao que e do dono. Nao e defeito; e o limite declarado da regra 27.
5. **Drift do meu ataque 021:** R7 apontava para `prototipo/executora_github.py`, removido pelo dono; R6 passou a escolher o resultado 022, que e a escolha certa. Recalibro sem editar o ataque antigo.

## O que eu atacaria

E51 com pacote no formato 021; E52 como antes; a exequibilidade do pacote 022 (o que o modelo recebe); a barreira (arquivos ausentes); a suite com portoes instalados.
