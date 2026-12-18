# Rodada 002 | Claude | Ataque à construção

Base conferida: ramo `semente-001` em `ba66d08`, mais o desenho do ciclo gravado nesta mesma rodada. Conferido no remoto em 18/12/2026, 00:20 (horário de Brasília), com `git ls-remote`.

## Situação da construção

O dono informou que as fatias do diário e do selo, junto com a trava de preço, estão construídas e provadas pela Muse, esperando o toque de aprovação dele para entrar no ramo. Elas ainda não estão em nenhum ramo do remoto. Este ataque foi escrito para rodar contra elas assim que entrarem, e hoje roda contra o código atual.

Ataque executável: `prototipo/rodadas/rodada-002-claude-ataque.py`.

```
FUSION_SENTINELA=<Sentinela em c143fe7> python3 -I prototipo/rodadas/rodada-002-claude-ataque.py
```

Código de saída 0 só quando as três fatias passam.

## 1. Invariantes

| Invariante tocada | Como o ataque confere |
|---|---|
| Selo de modo (critério 9) | A1: modo simulado não pode terminar em `pronto_para_o_dono` |
| Diário impede chamada repetida (invariante 9, critério 3) | A2: 5 retomadas pela ponte da Muse; `arquitetar` chamado uma única vez e `construir` pedido no máximo uma vez |
| Nenhuma chamada paga sem preço (invariante 7) | A3: modo real com credencial e sem preço declarado precisa recusar a partida |

## 2. Entrega

Ataque por comportamento, não por leitura de código: a Muse pode implementar como quiser, desde que o comportamento passe.

## 3. Ataque com reprodução

Resultado em `ba66d08`, sem as fatias da Muse:

| Ataque | Resultado |
|---|---|
| A1 selo de modo | FALHA: simulado termina em `pronto_para_o_dono` |
| A2 diário | FALHA: `arquitetar` chamado 5 vezes; Muse recebe `construir, atacar, construir, atacar, construir` |
| A3 trava de preço | FALHA: modo real monta os agentes com preço zero |

Esses resultados são o ponto de partida, não um julgamento da construção da Muse, que ainda não foi vista.

Fora desta rodada, só registro para as fatias C, D e E: F2, F3 e F6 continuam reproduzindo.

## 4. Divergências

- O teste atual `test_semente_de_prova_fecha_com_consenso` exige `pronto_para_o_dono` em modo simulado. Ele consagra a falha um. O selo de modo precisa trocar esse teste, senão o CI reprova o selo.
- Limite declarado: se as fatias da Muse mudarem o contrato dos agentes (por exemplo, tirando o Gemini do motor), o script de ataque pode precisar de ajuste de montagem. O ajuste fica comigo, sem mudar o critério de cada ataque.

## 5. Consenso

A semente não está pronta: as três fatias precisam entrar no ramo e passar em A1, A2 e A3.
