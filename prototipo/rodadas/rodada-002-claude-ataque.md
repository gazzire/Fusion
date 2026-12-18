# Rodada 002 | Claude | Ataque à construção

Base conferida: remoto `gazzire/fusion` em 17/12/2026, 23:58 (horário de Brasília), comando `git ls-remote origin`.

## Pacote devolvido: a construção não está no repositório

O dono informou que quem executa construiu, na rodada 002, o diário de rodada, o selo de modo e a trava de preço. No remoto, a ponta do ramo `semente-001` continua em `9e03b19` ("FUSION: regra do PR pela ponte da Muse"), a mesma da rodada 001. Não há diário, selo nem trava em nenhum ramo (`main` em `a697a56`).

Reprodução da ausência:

```
git ls-remote https://github.com/gazzire/fusion
# refs/heads/semente-001 -> 9e03b19...
grep -rn "diario\|modo_efetivo\|prova_do_motor" prototipo/
# nenhum resultado
```

Pela regra de pacote incompleto, não ataco o que não vejo. Nada desta construção foi conferido.

## 1. Invariantes

Sem construção visível, nenhuma invariante pôde ser conferida nesta rodada. As seis falhas da rodada 001 seguem reproduzíveis em `9e03b19` com `rodada-001-claude-repro.py`.

## 2. Entrega

O que este ataque vai executar quando a construção chegar ao ramo:

- Diário: retomar 5 vezes seguidas pela ponte de quem executa e provar que cada lado é chamado uma única vez por passo e que o custo soma entre execuções (falha quatro).
- Selo de modo: modo simulado não pode terminar em `pronto_para_o_dono` (falha um).
- Trava de preço: modo real com preço zero ou ausente não pode partir; 2 milhões de unidades de texto com preço declarado precisam disparar o teto de US$ 10 (falha cinco).

## 3. Ataque com reprodução

Sem falha reproduzida nesta rodada, porque não há construção para atacar.

## 4. Divergências

- Limite declarado: quem executa age sob a autorização do GitHub do dono. No GitHub, os empurrões dela aparecem como `gazzire`, então a regra "ninguém aprova o próprio trabalho" não pode ser conferida pelo autor do registro, só pelo diário. Proposta: o diário grava o lado que agiu em cada passo, e o ataque confere o diário, não o autor do registro.

## 5. Consenso

A semente não está pronta: falta a construção da rodada 002 chegar ao ramo `semente-001`.
