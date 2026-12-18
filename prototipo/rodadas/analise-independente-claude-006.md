# Analise independente | Claude | Rodada 006

Gravada antes de enfrentar as objecoes numeradas do Gemini.
Limite declarado sobre a ancora: `interpelacao-gemini-006.md` entrou
no meu contexto na leitura inicial dos arquivos da rodada, entao nao
posso jurar leitura sem ancora. Cada hipotese abaixo sai do codigo
(`prototipo/interpelacao_gemini.py`), do fluxo e do resultado da Muse,
e vem marcada como minha ou coincidente com o Gemini.

## Alvo

Correcao da rodada 005 (Muse, `6738d78` e `4ac5ca4`): E5 e E6, redacao
da chave, resposta sem texto ao proximo candidato e juiz com ataques
003 a 005. Resultado: `resultado-muse-rodada-005.json`.

## Leitura propria

1. **O que a correcao fecha.** E5 em `interpelacao_gemini.py:288-302`
   (leitura do corpo com `try` proprio), E6 em `:111-148` e `:331-387`
   (forma validada), O1b em `:73-93`, H3 em `:413,434-446`. Testes e os
   ataques 002 a 005 rodam limpos aqui.
2. **H1 (minha): E5 repetido por outro caminho, a excecao nasce dentro
   do `except HTTPError` no `print`.** `interpelacao_gemini.py:419-424`
   imprime o detalhe do erro dentro do `except urllib.error.HTTPError`.
   `UnicodeEncodeError` e `ValueError`, e o `except ValueError` irmao de
   `:434` nao pega excecao nascida no `except` de `:417`. Um corpo de
   erro JSON com `"\ud800"` solto vira `str` com substituto isolado e o
   `print` com saida `utf-8` estrita levanta. A mesma `str` faz
   `f.write` falhar em `:246-249` e em `:521-524`, deixando arquivo
   pela metade. A Muse consertou a regra 12 para a leitura do corpo, nao
   para o resto do corpo do `except`.
3. **H2 (minha): o juiz que "roda so se o arquivo existir".**
   `.github/workflows/claude-ataca.yml:73-81` testa `[ -f ... ]` antes de
   cada ataque. Apagar ou renomear um ataque desarma o juiz e o `julgar`
   termina verde. Quem executa tambem escreve no ramo: o desenho diz
   que ninguem aprova o proprio trabalho. Coincide com a O4 do Gemini.
4. **H3 (minha, limite): `modelos_disponiveis` sem repeticao e sem
   paginacao.** `interpelacao_gemini.py:111-148` faz um GET so, sem
   `nextPageToken` e sem repetir erro passageiro; a lista da conta
   falhando uma vez vira ausencia sem tentar nenhum modelo
   (`:407`, chamado fora do `try` por candidato). Ausencia fica
   declarada, entao nao e silencio; e limite, nao escape.
5. **H4 (minha): a prova da Muse.** O resultado afirma "11 dos 12 testes
   novos quebram no codigo anterior" e 42 testes na arvore versionada
   (`resultado-muse-rodada-005.json`, campo `prova`). Confiro as duas
   contagens contra `e7edc2b` e contra `git archive HEAD`, como pede a
   regra 9 e a regra 10 do desenho.
6. **H5 (minha): fechamento das disputas 7 e 8 pela construtora.** O
   pacote 005 mandou fechar com reproducao citada; a Muse fechou no
   mesmo empurrao da correcao. A reproducao citada roda aqui com saida
   zero, entao eu ratifico, mas o fechamento por quem executa e frouxo:
   `prototipo/disputas.py` nao guarda quem fechou.
7. **Fora do escopo desta leitura:** `main` le arquivos do FUSION fora
   do `try` (`interpelacao_gemini.py:474-477`); falha ali nao e "por
   causa do Gemini". Limite.

## O que espero do ataque

H1 e H2 sao candidatas a escape; H3 a limite; H4 e H5 conferencia.
