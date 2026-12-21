# Sintese | rodada 023

O que a divergencia ensinou:

1. **O Gemini acertou o fato e errou a causa.** O plano trazia mesmo `test_aceitacao_E53`, mas a Governanta nao alucinou: ela traduziu fielmente `dados.escapes` do meu pacote. A divergencia so se resolveu porque a reproducao seguiu o teste ate a linha que gera as fugas (`pacote_de_engenharia`), em vez de aceitar ou recusar a hipotese de alucinacao.
2. **O pacote do Claude falhou de novo, desta vez por incoerencia interna.** Na 022 faltava informacao ao executor; na 023 o pacote dizia duas coisas (instrucoes pedem dois testes, `dados.escapes` gera tres). A regra 29 exigia que pacote e codigo falassem o mesmo formato; faltava exigir que pacote e plano falassem o mesmo conteudo. A conferencia de `planejar` antes de gravar passou a comparar os ids de teste do plano com os nomes das instrucoes.
3. **Falha de suite se atribui pelo ambiente que a rodou.** As 11 falhas do resultado eram o `governanta.yml` sem os portoes, hoje corrigido. Atribui-las a "regressao estrutural" ou a "sujeira da Muse" (O1, O3, O4) sem ler o fluxo do commit gerador teria aberto rodada falsa.
4. **Resultado que trunca a evidencia limita o que se afirma.** `saida_testes` com 1000 caracteres nao lista os 26 erros restantes; declarar o resto como nao reproduzivel e honesto, e a lista de nomes de falha e melhoria do dono.
5. **Os escapes que dependem do dono seguem repetindo.** Tres rodadas seguidas (021, 022, 023) confirmam E51 e E52 porque a correcao e de arquivo existente. O pacote so escreve provas novas; limpa so quando o dono corrigir o arquivo.

Regra permanente: regra 31 em `FUSION-DESENHO-OFICIAL.md`.
