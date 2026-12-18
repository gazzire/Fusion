# Analise independente | Claude | Rodada 005

Gravada antes de enfrentar as objecoes numeradas do Gemini. Limite
declarado sobre a ancora: o texto de
`prototipo/rodadas/interpelacao-gemini-005.md` entrou no meu contexto
na mesma leitura inicial dos arquivos da rodada, entao nao posso
jurar leitura sem ancora. Por isso as hipoteses abaixo vem do codigo
(`prototipo/interpelacao_gemini.py`) e da diferenca de ramo, e cada
uma e marcada como minha ou como coincidente com o Gemini.

## Alvo

Correcao da rodada 004 entregue pela Muse em a0b874f:
`prototipo/interpelacao_gemini.py` (candidatos, troca de modelo,
ausencia declarada, instante com fuso), `testes/test_interpelacao_gemini.py`
e `resultado-muse-rodada-004.json`.

## Leitura propria

1. **O que a correcao fecha.** E1 (lista de candidatos,
   `interpelacao_gemini.py:88-110`, troca em `:239-272`), E3
   (excecoes de rede em `:261-272`, falha geral em `:331-341`) e E4
   (instante com fuso em `:123-146`) fecham os casos G1, G3a, G3b e
   G4 da rodada 004. A suite versionada roda 30 testes limpos.
2. **Hipotese H1 (minha): excecao dentro do `except` nao e pega
   pelo `except` irmao.** Em `interpelacao_gemini.py:247-250` o
   tratamento de `HTTPError` chama `erro.read()`. Se a leitura do
   corpo do erro falhar (conexao cortada, `IncompleteRead`), a
   excecao nasce dentro do `except urllib.error.HTTPError` e nao
   passa pelo `except (OSError, ...)` de `:261`. Ela sobe para
   `main` (`:331`), que grava ausencia com o primeiro modelo apenas
   e abandona os demais candidatos. Isso e o escape E1 por outro
   caminho: a cadeia da Regra 11 trunca.
3. **Hipotese H2 (minha): forma inesperada do JSON.** O tratamento
   cobre `ValueError` e `KeyError`, mas `texto_da_resposta`
   (`:276-287`) e `modelos_disponiveis` (`:79-84`) chamam `.get`
   sem checar tipo. JSON valido que nao seja objeto (lista, `null`),
   ou `content: null`, levanta `AttributeError`, que `main`
   (`:331-337`) nao captura. A instrucao 3 do pacote pedia
   "nunca sai com excecao nao tratada por causa do Gemini".
4. **Hipotese H3 (minha): resposta aceita mas vazia.** Modelo que
   responde 200 sem texto vai direto para ausencia (`:325`,
   `:326-330`) sem tentar o proximo candidato. Nao e o que o
   pacote pediu (404/indisponivel), entao tratar como limite, nao
   escape.
5. **Hipotese H4 (minha): `instante_gravado` com JSON nao objeto.**
   `dados.get` em `:135` com `dados` lista levanta `AttributeError`
   fora do `except (OSError, ValueError)` de `:132`.
6. **Chave em arquivo (coincide com o Gemini).** A chave vai em
   cabecalho (`:75`, `:218`), nao na URL; `str(HTTPError)` e
   `str(URLError)` nao trazem URL. Mas nao ha redacao: o corpo do
   erro (`mensagem_do_erro`, `:186-196`) vai para o arquivo
   versionado sem filtro. A afirmacao "nenhum motivo gravado carrega
   valor de chave" depende do servidor nunca ecoar a chave, nao do
   codigo.
7. **Escada de espera.** Ate dois tempos de 20 s por candidato
   (`:253`, `:269`) com `timeout=120` por chamada (`:222`): numa conta
   com muitos modelos flash o trabalho gemini-interpela pode passar
   de muitos minutos. Nao ha `timeout-minutes` no fluxo
   (`.github/workflows/claude-ataca.yml:74-96`). Observacao, nao
   escape.
8. **CI so roda o ataque 002.** O trabalho `julgar` roda a suite e
   `rodada-002-claude-ataque.py` (`claude-ataca.yml:69-72`); os
   ataques das rodadas 003 e 004 so rodam quando alguem os chama.
   Lacuna de cobertura do juiz, ja visivel antes desta rodada.
9. **Contagem.** Resultado da Muse diz 30 (suite do ramo) e 32
   (local com arquivo de configuracao). Cheguei a 30 limpo e com
   `FUSION_SENTINELA` apontado: nao reproduzo os 32.

## Respeito as invariantes tocadas

- Fonte do Claude so raciocinar e atacar: respeito; nao construo
  codigo de produto nesta rodada, so ataque e registro.
- Ataque so vale com reproducao: respeito; cada objecao tem caso
  executavel em `rodada-005-claude-ataque.py`.
- Credencial so em segredo: respeito; o ataque usa chave de teste
  fixa e nunca le segredo.
- Sentinela somente leitura: respeito; nada em `sentinela/` e
  escrito.
- Ninguem aprova o proprio trabalho / so o dono funde: respeito;
  nao fundo, nao aprovo.
- Parada exige 2 rodadas limpas e conjunto escondido limpo:
  respeito; a contagem de limpas sai do resultado, nao de opiniao.
