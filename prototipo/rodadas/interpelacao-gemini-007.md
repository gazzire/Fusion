# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante de Resiliência e Não-Interrupção (Nunca sair com exceção não tratada):** Tocada em `prototipo/interpelacao_gemini.py:651` e `:654`. A proteção contra falha de disco na gravação final desvia para `gravar_ausencia_declarada`, que executa nova operação de disco pelo mesmo caminho crítico.
2. **Invariante de Validação Estrita de Resposta:** Tocada em `prototipo/interpelacao_gemini.py:96` e `:462`. A substituição de caracteres não graváveis/substitutos por `U+FFFD` altera a semântica da carga antes ou durante a inspeção de resposta vazia.
3. **Invariante da Entrega Atômica e Juiz Determinístico:** Tocada em `.github/workflows/claude-ataca.yml:70-73` e na divisão do commit `b100e7f`. O empurrão quebrou a atomicidade prevista no desenho ("num único empurrão"), e a suíte quebrou o ataque de regressão H4 na árvore nova.

---

### Objeções Concretas

#### 1. Recursão de falha em `gravar_ausencia_declarada` sob falha de E/S
* **Evidência:** `prototipo/interpelacao_gemini.py:651`, `prototipo/interpelacao_gemini.py:654` e `prototipo/interpelacao_gemini.py:332`.
* **Problema:** Em `prototipo/interpelacao_gemini.py:651`, se `gravar_texto_atomico` falhar (disco cheio, cota excedida ou sistema de arquivos em modo somente leitura), a exceção é capturada em `:654` e despacha para `gravar_ausencia_declarada`. No entanto, em `prototipo/interpelacao_gemini.py:332`, `gravar_ausencia_declarada` chama novamente `gravar_texto_atomico` no mesmo diretório de destino, sem tratamento de exceção local. O erro de E/S se repetirá e subirá desprotegido, explodindo o processo sem emitir o diagnóstico estruturado no diário.
* **O que a reprodução deve testar:** Claude deve injetar falha de E/S (`OSError` / disco cheio) em `gravar_texto_atomico` tanto na tentativa principal quanto na gravação de ausência. A reprodução deve verificar se o processo explode com `OSError` sem tratamento ou se encerra de forma segura garantindo o registro no diário.

#### 2. Ambiguidade na detecção de "resposta vazia" pós-normalização com substituto isolado
* **Evidência:** `prototipo/interpelacao_gemini.py:96` e `prototipo/interpelacao_gemini.py:462`.
* **Problema:** A Muse afirma que "texto só com substituto isolado conta como resposta vazia e passa ao próximo candidato". Em `prototipo/interpelacao_gemini.py:96`, `normalizar_texto` converte substitutos isolados no caractere `\ufffd`. Se uma resposta da API contiver apenas `\ud800`, a normalização a transforma em `"\ufffd"`. Se `texto_da_resposta` (em `prototipo/interpelacao_gemini.py:462`) valida o texto após a normalização, a checagem booleana ou de comprimento (`bool("\ufffd") == True`, `len("\ufffd") == 1`) falha em identificar a carga como vazia, aceitando uma resposta espúria como texto legítimo. Se a checagem ocorre antes, operações de codificação na string original arriscam levantar `UnicodeEncodeError`.
* **O que a reprodução deve testar:** Claude deve simular uma resposta HTTP 200 contendo `{"candidates": [{"content": {"parts": [{"text": "\ud800"}]}}]}` e verificar se o motor passa imediatamente para o próximo candidato ou se aceita a string `"\ufffd"` como interpelação válida gravada no disco.

#### 3. Supressão indiscriminada de bugs internos sob o rótulo de `falha_no_tratamento`
* **Evidência:** `prototipo/interpelacao_gemini.py:518`, `prototipo/interpelacao_gemini.py:542` e `prototipo/interpelacao_gemini.py:567`.
* **Problema:** Ao isolar os tratamentos de erro em blocos próprios para evitar quebra por exceção interna, `falha_no_tratamento` captura `Exception` ampla e converte qualquer falha em descarte silencioso do candidato atual para tentar o próximo. Erros de código como `TypeError`, `AttributeError` ou falhas de formatação de string no tratamento de diagnóstico não sobem nem são diferenciados de erros de transporte real, mascarando defeitos de implementação dentro do próprio tratador.
* **O que a reprodução deve testar:** Claude deve injetar um erro interno de programação (ex: `AttributeError` forçado no corpo do tratamento de `HTTPError`) e provar se a cadeia mascou o defeito tentando o próximo candidato em vez de sinalizar corrupção no manipulador.

#### 4. Quebra de contrato da suíte de regressão no ataque H4
* **Evidência:** `testes/test_interpelacao_gemini.py:495` e a declaração de limites em `resultado-muse-*.json`.
* **Problema:** A Muse admite nos limites declarados que o ataque H4 da rodada anterior falhou na árvore comprometida ("H4 confirma apenas na contagem historica: a arvore nova tem 45 testes, nao 42..."). Um teste de ataque que falha na ponta da árvore não pode ser descartado como "limite declarado". A quebra da contagem exata no ataque executável do Claude comprova que a prova de regressão do CI está descalibrada e permite que mudanças arbitrárias na quantidade de testes passem sem escrutínio determinístico.
* **O que a reprodução deve testar:** Claude deve executar o script de ataque da rodada 006 diretamente na raiz da árvore atual e expor o código de saída diferente de zero decorrente da discrepância de contagem em H4, sem tolerar exceções manuais fora do código.

#### 5. Quebra da atomicidade da entrega por desvio do gatilho do CI
* **Evidência:** `.github/workflows/claude-ataca.yml:70-73` e registro de entrega `b100e7f`.
* **Problema:** O desenho oficial (Passo 2 do Ciclo Automático) determina que a entrega da Muse ocorre "num único empurrão". A Muse fracionou a entrega em dois commits (`b100e7f` via interface web e o empurrão do snapshot depois). Com o fluxo do GitHub Actions alterado em `b100e7f` antes do restante dos arquivos, os passos de validação executaram em um estado transiente da árvore de trabalho onde os novos testes e correções ainda não estavam presentes, criando uma lacuna cega onde o CI pode rodar testes desatualizados com o workflow novo.
* **O que a reprodução deve testar:** Claude deve validar se a árvore intermediária criada pelo commit web `b100e7f` passa verde no CI e se essa quebra de atomicidade gerou dois disparos concorrentes de orquestração na mesma semente.
