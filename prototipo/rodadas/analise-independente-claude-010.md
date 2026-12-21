# Analise independente do Claude | rodada 010

Limite de ancora declarado: o `interpelacao-gemini-010.md` ja estava no
ramo quando comecei; li o estado, o diario e o codigo antes de abrir as
objecoes, mas nao posso afirmar leitura sem nenhuma ancora, porque as
rodadas 008 e 009 e o pacote pendente ja me apontam os mesmos tres
pontos. Registro o que vi no codigo, com arquivo:linha.

## 1. A construcao nao mudou desde o ataque 009

- `git diff 687ee1c..HEAD --stat`: um arquivo, `prototipo/rodadas/interpelacao-gemini-010.md`. Nenhum codigo, teste ou fluxo.
- Nao existe `resultado-muse-rodada-009.json` nem `tomada-rodada-009-*.json`: a Muse ainda nao tomou o pacote `rodada-009-corrigir-e14-a-e16`.
- O ultimo resultado da Muse segue sendo `resultado-muse-rodada-008.json`, o mesmo que ataquei na rodada 009.

Leitura: esta rodada e reapreciacao da mesma construcao, nao construcao nova. Nao ha como contar rodada limpa nem suja nova; o contador nao se mexe.

## 2. O que o codigo mostra hoje

- `prototipo/adaptadores/muse_estado.py:68` apaga o resultado da Muse (`resultado.unlink()`) dentro de `_pedir`, antes de o motor chamar o diario (`prototipo/motor.py:125`). E o E14.
- `prototipo/motor.py:249` faz `revisao.get("melhorias") or []` e itera sem tipo. E o E15.
- `prototipo/motor.py:298` le so `concorda is True`; `de_pe` nao aparece no portao. E o E16.
- `.github/workflows/claude-ataca.yml:42` decide por `git diff --name-only HEAD^ HEAD`: um registro so com o fluxo nao acorda o Claude. O orquestrador (`.github/workflows/orquestrador.yml:13`) filtra o empurrao por caminho `resultado-muse-*.json`.

## 3. Achado proprio, nao vindo do Gemini: ambiguidade no MEU pacote

O pacote `rodada-009-corrigir-e14-a-e16` manda bloquear `de_pe` falso "SEM melhorias" e seguir para correcao quando ha melhorias. Mas `revisao_feita` vira True na primeira revisao (`prototipo/motor.py:247`) e a revisao nao e refeita; o caminho final (`prototipo/motor.py:271`) reaproveita a mesma revisao. Uma revisao `de_pe: False` com melhorias corrige, e depois o portao final leria o `de_pe` velho. A Muse pode implementar de dois jeitos (bloquear sempre; ou ignorar apos correcao), e o segundo reabre o E16 por outro lado. Corrijo o pacote: `de_pe` diferente de True bloqueia o portao sempre, mesmo apos a correcao; nova revisao e melhoria futura, estacionada.

## 4. Hipoteses para o ataque 010

- H1 a H3: as tres objecoes do Gemini que coincidem com E14 a E16 continuam reproduzindo contra a mesma arvore.
- H4: o empurrao em dois registros acorda o ciclo fora de hora? Reproduzir a guarda do fluxo contra um registro so com o fluxo.
- H5: as disputas 17 a 20 foram fechadas com o ataque 008 ainda vermelho? Rodar o 008 atual e o original.
- H6: o pacote pendente continua completo e reproduzivel (o ataque 009 sai 1 hoje, precisa sair 0 depois).
