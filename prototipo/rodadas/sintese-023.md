# Sintese | rodada 023

O que a divergencia ensinou:

1. **O Gemini acertou o fato e errou a causa.** O plano trazia mesmo `test_aceitacao_E53`, mas a Governanta nao alucinou: ela traduziu fielmente `dados.escapes` do meu pacote. A divergencia so se resolveu porque a reproducao seguiu o teste ate a linha que gera as fugas (`pacote_de_engenharia`), em vez de aceitar ou recusar a hipotese de alucinacao.
2. **O pacote do Claude falhou de novo, desta vez por incoerencia interna.** Na 022 faltava informacao ao executor; na 023 o pacote dizia duas coisas (instrucoes pedem dois testes, `dados.escapes` gera tres). A regra 29 exigia que pacote e codigo falassem o mesmo formato; faltava exigir que pacote e plano falassem o mesmo conteudo. Antes de gravar, o Claude compara os ids de teste do plano com os nomes das instrucoes.
3. **Falha de suite se atribui pelo ambiente que a rodou.** As 11 falhas do resultado eram o `governanta.yml` sem os portoes, hoje corrigido. Atribui-las a "regressao estrutural" ou a "sujeira da Muse" (O1, O3, O4) sem ler o fluxo do commit gerador teria aberto rodada falsa.
4. **A arvore do dono muda enquanto o Claude ataca; o ataque que nao integra o remoto afirma sobre arvore que ja nao existe.** O push foi recusado duas vezes: o remoto trazia a correcao de E51 a E53 e depois a de E55, e parte do meu ataque confirmava defeitos ja corrigidos. Integrar e refazer cada item na arvore vigente evitou gravar quatro escapes velhos como atuais. Regra: integrar antes de fechar o veredito.
5. **Correcao do dono carrega o mesmo risco da construcao: a prova da correcao leu o pacote vigente.** O teste de E51 espera o pacote 021 e le o arquivo do ramo, que muda toda rodada; a suite ficou vermelha e nenhuma construcao fecharia `testes_ok` (o dono corrigiu com fixture congelada em `cc04f04`). A licao da regra 30c (prova de formato nao le o pacote vigente) vale para quem corrige, nao so para quem ataca.
6. **A correcao de classe cobre o nivel mais fundo, ou o defeito reaparece abaixo.** O dono recusou campo desconhecido no topo, em `dados`, em `dados.plano` e no escopo, mas nao em `tarefas[]` (E57); e o caminho nao normalizado que `interpretar_resposta` ja recusa derruba `planejar` com excecao crua (E56). A varredura de caminho e de campo vai ate a folha.

Regra permanente: regra 31 em `FUSION-DESENHO-OFICIAL.md`.
