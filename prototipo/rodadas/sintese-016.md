# Sintese da rodada 016 (reapreciacao)

## O que a divergencia ensinou

1. **O1 tem premissa certa e conclusao errada.** A entrega da Muse sobre as dez e de fato so documental, e a construcao de E23 a E25 de fato nao mudou. Mas o commit `8259edd` e outra tarefa (`analise-das-dez`), vem depois da tomada da correcao, e nao mexe em `estado.json` nem em `pacote-muse.json` (Q1). Documental nao e desvio quando a ordem do dono e documental.
2. **O2 confundiu dois campos de tarefas diferentes.** `o_que_ainda_nao_foi_conferido` diz respeito a analise das dez, nao a correcao (Q2). E ele mora no `.json`, nao na linha `analise-das-dez-melhorias.md:3` que a objecao cita (Q1b): regra 22 de novo, linha se confere pelo conteudo e pelo lugar.
3. **A reproducao "injete carga em `:175`" prova o escape, nao a omissao da Muse.** 50 processos reais deram dupla concessao em 2 de 3 repeticoes (P1); isso e E23, ja confirmado desde a 012 (L1). Corrida persistente numa construcao nao corrigida e o estado esperado de um pacote tomado e nao entregue.
4. **A fila das dez nao pode furar a correcao.** A propria ordem manda "uma por vez, sem misturar pacotes". Escape confirmado bloqueia a rodada; as nove analises restantes esperam a entrega.
5. **Premissa da melhoria 2 reproduzida:** os `casos_escondidos` ainda vivem no JSON da semente, dentro da arvore que a executora le (`prototipo/juiz.py:64`). E o que a fatia tres pretende corrigir.

## Regra permanente

Regra 24 do `FUSION-DESENHO-OFICIAL.md`: interpelacao e objecao nao se reescrevem no mesmo nome de arquivo; cada texto novo ganha numero proprio, e resposta cita o commit do texto que enfrentou.

## Estacionado e aberto

Disputa 47 aberta e fechada. 37, 38 e 39 abertas (E23 a E25 aguardam a Muse). 46 aberta, aceite condicionado. 44, 41, 36, 27, 22, 16, 13 e 6 estacionadas. Mudanca de codigo da regra 24 (gravar interpelacao com numero novo em `prototipo/interpelacao_gemini.py`) estacionada na disputa 48: fora do escopo do pacote de correcao.
