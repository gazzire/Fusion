# Sintese da rodada 017 (rodada 13 do contador)

## O que a divergencia ensinou

1. **A correcao E23 a E25 de pe, e o buraco ficou na classe vizinha.** A trava `fcntl.flock`, o temporario unico e a releitura aguentam 50 processos reais, ENOSPC e leitora antiga (ataques 013 e 016 saem 0). O que escapou e a mesma classe de E24 por outro caminho: a captura da gravacao pega so `OSError`, e texto de fora com substituto isolado sai `UnicodeEncodeError` (E26). "Nenhuma excecao crua" e promessa do modulo inteiro, nao so do sistema de arquivos (regras 14 e 16 de novo).
2. **Hash de `ast.dump` nao e estavel entre versoes (E28).** O mesmo simbolo tem impressoes diferentes em 3.12 e 3.14. Os testes novos passam porque cunham e conferem no mesmo Python, e a promessa "estavel entre versoes" ficou sem prova cruzada.
3. **Copiar o coletor para nao depender do irmao custou a paridade (E29).** Tres coletores, e 15 de 878 simbolos unicos para o kernel saem recusados por disputas. A ordem do dono mandava chamar `verify_evidence`.
4. **Contrato de evidencia igual em todo modulo (E27).** A biblioteca recusa fora da arvore e linha fora do arquivo; disputas aceita `/etc/hostname:1` e `arquivo:99999`.
5. **Teste que passa com a regra removida nao prende a regra (E30).** A mutacao que remove a recusa por ambiguidade deixa os sete testes verdes, e o criterio da ordem (duplicidade, constante de modulo) nao foi coberto.
6. **Reparo de ataque tem que manter a cobertura (E31).** O G2 aceitava "quebra declarada" e deixava de rodar Q3 a Q8 do original contra a arvore; existia reparo sem a perda (apontar a raiz de disputas para pasta com `x.py` e rodar o original inteiro, so `Q8` confirma). Recalibrei o G2 do 009 desse jeito nesta rodada: a recalibragem e do Claude (regra 21).
7. **Objecoes do Gemini:** O1 certa em parte (o reparo perdeu independencia, nao mascarou defeito), O2 errada (a raiz vem de `__file__`), O3 errada como defeito (sem vazamento, suite 184 OK), O4 errada na tese e certa na lacuna que expoe (E30). A conferencia de que "a linha contem o que a objecao diz" (regra 22) valeu: `rodada-009-claude-ataque.py:127` era a atribuicao de `confirmados_antigo`, o hunk estava em `:134`.

## Regra permanente

Regra 25 do `FUSION-DESENHO-OFICIAL.md`: evidencia por simbolo com uma fonte e impressao independente da versao do Python, contrato igual nos modulos, texto de fora normalizado antes de gravar, teste que prende pela mutacao, e reparo de ataque que preserva a cobertura.

## Estacionado e aberto

Disputas 49 a 54 abertas (E26 a E31; a 54 so fecha com a execucao do 009 recalibrado), 55 fechada. 46 aberta (aceite condicionado). 44, 41, 36, 27, 22, 16, 13, 6 e 48 estacionadas. Fora do escopo: aposentar o formato antigo, migrar as citacoes dos ataques (a ordem diz que so aposenta com os ataques 002 a 016 a cem por cento no formato novo, e a impressao estavel vem antes), Porteiro e executora do GitHub (sem ataque nesta rodada).
