# Sintese da rodada 007

## O que a divergencia ensinou

1. **Licao de classe de falha se varre no projeto, nao no arquivo
   apontado.** A regra 14 (texto de fora normalizado antes de
   gravar) foi cumprida em `interpelacao_gemini.py` e esquecida no
   diario (`prototipo/diario.py:107-108`) e no motor
   (`prototipo/motor.py:333,344,350,352`), por onde passa toda
   resposta real. A mesma licao ja tinha se repetido de E5 para E7
   dentro de um arquivo; agora repetiu entre arquivos (E9).
2. **O melhor ponto de correcao e a entrada.** Texto de fora entra
   por `extrair_json` (`prototipo/adaptadores/base.py:21`); normalizar
   ali e defender de novo na gravacao do diario e do motor fecha a
   classe, em vez de cacar cada `write`.
3. **Defeito do proprio ataque conta.** O H4 do meu ataque 006
   comparava igualdade com 42 testes e envelheceu (45). O Gemini
   apontou o sintoma (O4) e a causa era minha, nao da construcao.
   Ataque que ratifica contagem usa piso; igualdade quebra a cada
   teste novo.
4. **A objecao do Gemini que nao vira escape ainda ensina.** O3
   (bug interno no tratador some sem rastro quando outro candidato
   responde) e observabilidade real, mas a regra 14 manda contar e
   seguir. Fica estacionada, nao construida.
5. **Entrega em dois registros e segura quando a guarda e honesta.**
   `b100e7f` so toca o fluxo (`atacar=false`), `739dc91` traz o
   resultado (`atacar=true`): um acordar so. O risco que sobra e o
   `julgar` fazer checkout do ramo e nao do SHA (limite P5b).
6. **O juiz nao roda o ataque da rodada corrente.** O padrao e entrar
   na correcao seguinte; por isso o pacote 007 pede 006 e 007 no juiz,
   com historico completo (`fetch-depth: 0`), porque ambos usam `git`.

## Regras que entram no desenho oficial

Itens 1 e 2 viram a regra 16 em `FUSION-DESENHO-OFICIAL.md`.

## Dissenso e estacionado

- Dissenso do Gemini (disputa 15): sustenta, sem reproducao de
  escape, que disco falhando nas duas gravacoes deveria deixar
  diagnostico (O1), que o bug mascarado exige rastro (O3) e que a
  contagem exata prende a regressao (O4, procedente quanto ao
  ataque velho, corrigido).
- Estacionado (disputa 16): ataque esvaziado passa o juiz, piso de
  testes no CI, rastro do bug no tratamento, checkout do juiz por
  SHA, `Infinity` em `estado.json`.
