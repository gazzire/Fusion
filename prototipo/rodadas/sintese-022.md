# Sintese | rodada 022

O que a divergencia ensinou:

1. **O erro foi do pacote do Claude, nao so da executora.** O pacote 022 pedia prova que chama funcoes de um arquivo que a Governanta nunca mostra ao modelo. A rodada anterior ja tinha a regra 27 (tarefa so vale se quem executa consegue cumpri-la) e eu a apliquei a "arquivo existente" mas nao a "informacao ausente". Quem grava pacote confere o que o executor recebe, nao so o que o pacote declara.
2. **A objecao do Gemini tinha fato verdadeiro e citacao falsa.** `testes_ok: false` e "got 0" estao no resultado; `::51#impressao`, `ESTADO::...` e `testes/test_aceitacao_e51_e52.py:44` nao resolvem na arvore. Fato sem citacao conferivel nao fecha nem abre disputa; vira pista que o Claude reproduz por conta propria (E53).
3. **Ataque que le o arquivo real do ramo para provar um defeito de formato some quando o proprio ramo e corrigido.** E51 deixou de aparecer na 021-R1 porque o pacote 022 ja estava no formato certo; o defeito de codigo seguiu. Prova de defeito de formato usa pacote sintetico no formato antigo.
4. **Suite local sem as dependencias declaradas fica vermelha e isso e ambiente.** O ataque verifica o import antes e declara NAO RODOU, nunca verde nem falha.

Regra permanente: regra 30 em `FUSION-DESENHO-OFICIAL.md`.
