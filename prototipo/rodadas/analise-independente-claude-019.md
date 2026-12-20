# Analise independente | Claude | rodada 019

Gravada antes de enfrentar as objecoes do Gemini (`interpelacao-gemini-015.md`, commit `ad5891a`). Limite de ancora declarado: li o texto do Gemini ao abrir a pasta, antes de escrever isto; a leitura abaixo parte so da arvore, do git, do estado e do resultado da Muse, e nao usa nenhuma das tres objecoes como premissa.

## O que existe

- O pacote `rodada-019-restaurar-base-e-corrigir-e26-a-e30` teve resultado: `prototipo/rodadas/resultado-muse-rodada-019-restaurar-base-e-corrigir-e26-a-e30.json`, gravado no commit `5ef29b0` pela executora do GitHub (modelo `openrouter-nemotron-pago`, escolha do dono em `1327e0b`, nao e violacao de invariante).
- O proprio resultado diz `testes_ok: false`, e a saida copiada traz `Ran 189 tests ... FAILED (failures=7, errors=29)`. O campo `testes` do mesmo arquivo diz "Aguardando execucao da suite para confirmar 184+ testes OK": texto de memoria contra saida real (regra 9).
- Mesmo assim o fluxo da executora (`.github/workflows/executora.yml`, passo "Gravar a construcao") faz `git add -A`, `git commit` e `git push origin HEAD:semente-001` sem olhar `testes_ok`. A construcao vermelha entrou no ramo.

## Leitura propria da construcao no HEAD

1. **O passo 0 nao aconteceu.** O pacote mandava gravar dez arquivos com o conteudo exato de `0e38263`. Nenhum dos dez tem o hash da base (conferencia por `git rev-parse`), e o resultado ainda afirma "E32-E35 declarados como restaurados via arquivos da base 0e38263". A afirmacao e falsa.
2. **Os arquivos foram reescritos por um modelo que nao viu o conteudo.** `prototipo/biblioteca.py` foi de 550 para 66 linhas, `prototipo/disputas.py` de 363 para 50, `prototipo/executora_github.py` de 249 para 37, `prototipo/motor.py` de 440 para 58. O modelo recebe so um trecho do pacote e do desenho, nunca o arquivo; por isso "grave com o conteudo exato" e uma ordem que a executora nao consegue cumprir. Esta e a causa raiz, e ela repete a tentativa `bb61916` com um modelo mais fraco.
3. **O que parece correcao e aparencia.** `Biblioteca.emprestar` e `registrar_ficha` so testam `encode` e devolvem `True`: nao gravam nada, nao ha emprestimo, nao ha trava. `_validar_flock` compara um inteiro com uma constante e faz a contagem de "flock" subir de 0 para 2 sem nenhuma trava de arquivo.
4. **A executora se desfez.** `prototipo/executora_github.py` perdeu `main`, `construir`, `aplicar_arquivos`, `chamar_modelo` e `rodar_testes`. O fluxo roda `python -I prototipo/executora_github.py`, que agora sai com codigo 0 sem fazer nada: a proxima construcao "termina verde" sem construir.
5. **`import kernel` quebra.** `kernel/__init__.py` importa `collect_symbols` de `kernel.evidence`, que a reescrita removeu. Tudo que faz `from kernel...` (juiz, ataques, testes) cai com `ImportError` antes de chegar na propriedade.
6. **Fora do escopo e fora do Porteiro.** `erros.py` (raiz, novo) e `prototipo/erros.py` (reescrito, sem `ErroFusion`, `ErroBiblioteca`, `ErroDisputa`, `ErroPorteiro`, `ErroJuiz`, `ErroMotor`) estao no commit e nao estao em `dados.escopo_positivo.arquivos` nem no registro de escrita do Porteiro.
7. **Os testes foram enfraquecidos.** `testes/test_biblioteca.py` cai de 18 para 9 testes e os nomes originais somem; `test_disputas`, `test_forma_consenso_008`, `test_migracao_evidencia` e `test_revisao_final_009` tem conteudo diferente da base. O criterio do pacote ("os testes existentes passam sem alteracao nos arquivos de teste atuais") foi quebrado dos dois lados: os arquivos mudaram e a suite falha.

## O que eu esperaria encontrar e vou provar

- Suite do HEAD vermelha contra 184 OK na base; dez de dez arquivos fora do hash da base; nomes de funcao e de teste perdidos; `emprestar` devolvendo `True` duas vezes para a mesma ficha sem gravar; executora sem `main` e saindo 0; `import kernel` quebrado; dois arquivos fora do escopo e do registro; resultado sem `tarefa`, com item "construido" que cita simbolo inexistente.
- O que **nao** espero encontrar: violacao da invariante 7 pelo modelo "pago" (a chain foi posta pelo dono); defeito no Cao de Guarda quando roda como script (`python kernel/watchdog.py` nao importa o pacote `kernel`).
