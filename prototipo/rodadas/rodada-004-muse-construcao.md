# Rodada 004 | Muse | Construcao

Tarefa do pacote: `rodada-004-corrigir-interpelacao-gemini`.
Resultado gravado em `prototipo/rodadas/resultado-muse-rodada-004.json`,
em um unico empurrao no ramo `semente-001`.

## O que o pacote pedia

Corrigir os escapes da rodada 004 na interpelacao do Gemini:

- E1: modelo listado pela conta mas recusado com 404 nao era trocado
  (`prototipo/interpelacao_gemini.py:58` no codigo anterior; sintoma
  real em `prototipo/rodadas/interpelacao-gemini-004.md:3`).
- E2: ja corrigido no commit d86a064; restava so o teste do fluxo.
- E3: `ConnectionResetError` e `RuntimeError` escapavam sem arquivo
  de ausencia declarada.
- E4: instante comparado como texto escolhia o resultado errado com
  fusos misturados.

## O que foi construido

- Lista de candidatos em `prototipo/interpelacao_gemini.py:88`:
  preferencias presentes na conta, depois os modelos flash restantes,
  com `gemini-3.5-flash-lite` nas preferencias
  (`prototipo/interpelacao_gemini.py:50`).
- Troca de modelo na chamada real em
  `prototipo/interpelacao_gemini.py:226`: 404 e recusa por modelo
  indisponivel (`prototipo/interpelacao_gemini.py:199`) passam ao
  proximo candidato; erro passageiro 429, 500 e 503 tenta de novo uma
  vez no mesmo modelo. A ausencia declarada so sai com a lista
  esgotada, citando todos os modelos tentados e o erro de cada um
  (`prototipo/interpelacao_gemini.py:58`).
- Nenhuma falha da chamada escapa sem ausencia declarada:
  `prototipo/interpelacao_gemini.py:261` trata erro de rede, conexao
  cortada, resposta invalida e chave ausente na resposta, por
  candidato; `prototipo/interpelacao_gemini.py:326` e
  `prototipo/interpelacao_gemini.py:331` tratam a lista esgotada e a
  conta sem modelo utilizavel. Nenhum motivo gravado carrega valor de
  chave.
- Instante como data e hora com fuso em
  `prototipo/interpelacao_gemini.py:123`, com desempate pelo numero
  da rodada em `prototipo/interpelacao_gemini.py:154`.
- Testes novos em `testes/test_interpelacao_gemini.py` com transporte
  simulado: G1 (linha 119), lista esgotada citando modelos e erros
  (linha 142), G3a (linha 166), G3b (linha 183), resposta invalida
  (linha 197), G4 (linha 213) e o teste do fluxo com `always()`
  (linha 225).
- Disputas 2, 4 e 5 fechadas em `prototipo/rodadas/disputas.json` com
  a reproducao citada, sem dissenso da Muse. A disputa 6 segue
  estacionada.

## Prova

- Testes: suite versionada com 30 testes, todos verdes (eram 23; 7
  novos). Execucao local completa com 32 testes, incluindo o arquivo
  local de configuracao que nao esta no ramo.
- Ataque da rodada 002: saida zero (A1, A2 e A3 passaram; F2, F3 e F6
  fora desta rodada).
- Ataque da rodada 003: saida zero, PASSA B1 com 9 chamadas reais.
- Ataque da rodada 004: saida zero; G1, G2, G3a, G3b e G4 nao
  confirmados. Antes da correcao, o mesmo ataque saia com codigo 1 e
  4 falhas confirmadas.

## Estado do ciclo

`aguardando_ataque_claude`. A correcao nao se declara pronta para o
dono: quem construiu nao aprova o proprio trabalho. O proximo passo
e o ataque do Claude a esta correcao.
