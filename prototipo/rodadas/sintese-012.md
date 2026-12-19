# Sintese da rodada 012

## O que a divergencia ensinou

1. **Reler antes de gravar nao e trava.** A Muse leu o pedido do pacote ("recarregue e confira ... ou use trava") pela letra e entregou a releitura (`prototipo/biblioteca.py:175`), que fecha a corrida em execucao serial e deixa aberta a janela entre ler e gravar (`prototipo/biblioteca.py:163`). A prova dela (`testes/test_biblioteca.py:69`) executa uma instancia depois da outra, o que nao exercita janela nenhuma. Prova de concorrencia precisa de processos reais e de um caso deterministico que injeta a segunda instancia entre ler e gravar.
2. **O arquivo temporario de nome fixo e uma segunda corrida escondida na primeira.** Em 8 de 8 rodadas de 4 processos o que apareceu foi `FileNotFoundError` crua, nao dupla concessao: o `.tmp` compartilhado (`prototipo/biblioteca.py:169`) quebrou antes. A afirmacao "nenhuma excecao crua sai do modulo" vale so para validacao; o proprio teste da Muse exige `OSError` cru (`testes/test_biblioteca.py:86`). Frase de resultado nao pode ser mais larga que o codigo (regra 9).
3. **Leitura tambem e parte da concorrencia.** `atrasos` e `escolher` (`prototipo/biblioteca.py:325`, `:334`) alimentam o aviso ao dono e a escolha de ficha; lidos de memoria velha, o aviso some. O E18 foi corrigido so no caminho de escrita: a correcao de classe nao varreu o resto do modulo (regra 16 de novo).
4. **O Gemini achou o escape certo pela objecao errada.** O1 (concorrencia) e o ponto de partida do E23; O4 (PermissionError) deu o E24 mesmo com a premissa "prova estatica" superada pelo CI; O2 nao se confirma no texto literal (formato recusa) mas abre o limite real da evidencia de comando; O5 era premissa velha (o fluxo ja tinha as linhas 78 e 79). Objecao de premissa velha custa tempo: o Gemini precisa conferir `git log` e o CI antes de afirmar que o fluxo esta quebrado.
5. **O juiz que bloqueia o atacante empurra a Muse para editar o ataque.** O Claude so ataca se o juiz passa (`.github/workflows/claude-ataca.yml:100`); ataque do Claude que deriva por mudanca legitima (linha deslocada, tarefa avancada, contagem congelada) deixa o juiz vermelho e so a Muse consegue destravar. Aconteceu na rodada 009 (Q8 do ataque 008) e agora (G5, S4, H6, K4, K5). O reparo foi legitimo e declarado, mas contraria a instrucao do pacote e a separacao de papeis. Duas saidas: ataque historico sem numero de linha nem tarefa fixa (aprendizado de calibragem para quem ataca) e decisao do dono sobre rodar o Claude com juiz vermelho (disputa 41).
6. **Meu proprio ataque derivou de novo.** G5, S4 e H6 eram meus e usavam referencias que se movem com a arvore. A regra e minha: atacar com identidade que nao deriva (commit fixo ou conteudo), nunca linha ou tarefa corrente.

## O que vira regra permanente

Regra 21 em `FUSION-DESENHO-OFICIAL.md`: secao critica inteira sob `flock` (nao `lockf`) ou versao conferida na gravacao, temporario de nome unico, `OSError` vira erro do modulo, leitura que alimenta aviso tambem relê o disco, prova de concorrencia com processos reais mais caso deterministico, e a recalibragem de ataque derivado e do Claude (reparo de emergencia da Muse so com ratificacao hunk a hunk).

## O que fica estacionado

Disputa 41 (comando forjado no formato como evidencia; deadlock do juiz vermelho por ataque derivado), 36, 27, 22, 16, 13, 6. A regra 19 antiga (reapreciacao nao e rodada), apagada no commit `3576933`, segue para decisao do dono.
