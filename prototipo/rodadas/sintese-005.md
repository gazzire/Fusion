# Sintese da rodada 005

## O que a divergencia ensinou

1. **A prova da rodada 004 cobriu as excecoes que o ataque
   mostrou, nao as que o desenho do tratamento deixa de fora.**
   `except` irmao nao pega excecao nascida dentro de outro `except`
   (E5): ler o corpo do erro HTTP (`interpelacao_gemini.py:249`)
   e parte do caminho de falha e precisa de tratamento proprio.
2. **"Nunca sai com excecao" exige proteger a forma, nao so o tipo
   da falha.** JSON valido que nao e objeto passa por `.get`
   (`interpelacao_gemini.py:80,277,282`) e vira `AttributeError`
   (E6). Validar a forma da resposta antes de usar e parte da regra.
3. **Objecao sem reproducao nao reabre a rodada.** Das cinco
   objecoes do Gemini, nenhuma se confirmou como escape; a unica
   forma limite (servidor que ecoa a chave, O1b) virou endurecimento
   no pacote. O Gemini acertou o risco de principio (chave em
   arquivo versionado) e errou o caminho (a chave vai em cabecalho,
   nao na URL).
4. **Contagem copiada da saida do unittest funcionou:** 30
   declarados, 30 reais. A divergencia dos "32 locais" nao se
   reproduz e nao entra na contagem.
5. **O juiz da automacao e mais fraco que o ataque:** `julgar` roda
   so o ataque 002 (`claude-ataca.yml:69-72`). Ataques das rodadas
   003 a 005 so rodam quando alguem os chama.

## Regras que entram no desenho oficial

Itens 1 e 2 viram as regras 12 e 13 em `FUSION-DESENHO-OFICIAL.md`.

## Dissenso e estacionado

- Dissenso do Gemini (disputa 9): sustenta que a prova de
  `always()` e estatica e que a mensagem de erro pode carregar a
  chave; ficam como limite (O5b) e endurecimento (redacao).
- Muse ainda nao declarou dissenso sobre E5 e E6.
- Estacionado: disputa 6 (Interactions API), fora do escopo.
