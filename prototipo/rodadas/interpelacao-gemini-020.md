# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante de Rastreabilidade e Formato de Citação de Entrega (Regras 9, 17 e 19 do Desenho):** Todo item declarado em `construido` dentro de `resultado-muse-*.json` deve citar estritamente `arquivo:linha` referente a linha existente no diff do commit, para validação determinística por máquina.
2. **Invariante de Isolamento e Especificidade Probatória de Escapes (Regra 10 do Desenho):** Um caso de prova de escape não pode mascarar erros genéricos de runtime sob o rótulo de escape confirmado, nem pode depender da estabilidade de outro caso no mesmo arquivo de execução linear.
3. **Invariante de Integridade de Processo de Teste:** O harness de teste que invoca subprocessos não pode ignorar o status de terminação (`exit code`) do script sob prova nem mascarar quebras inesperadas do interpretador.

---

### Objeções Concretas

#### 1. Violação do formato estrito de citação mecânica em `construido`
- **Evidência:** `RESULTADO DA MUSE::construido#provas/aceitacao_e56_e57.py:execucao`
- **Interpelação:** O item `provas/aceitacao_e56_e57.py:execucao` não possui número de linha. As Regras 9, 17 e 19 determinam explicitamente que todo item de `construido` deve citar `arquivo:linha` existente no diff do commit. Substituir a linha inteira por `:execucao` quebra qualquer conferência mecânica do CI ou do orquestrador que faça parsing numérico (`int(linha)`) para checar a presença no diff do git. Por que a Muse declarou um símbolo em vez da linha numérica exigida pelo próprio contrato da tarefa?
- **O que a reprodução deve testar:** Um validador estrito de conformidade de schema sobre `resultado-muse-*.json` que aplique `split(':')` e tente validar a linha como inteiro presente no diff da revisão `f7dbeba9481a7c076520455c1de975a87a86e07a`.

#### 2. Prova de E56 captura `BaseException` genericamente e induz falso positivo de confirmação
- **Evidência:** `RESULTADO DA MUSE::plano.lacunas[0].problema#chame g.planejar(P56) dentro de try/except BaseException. CONFIRMADO se lancar (causa: nome do tipo da excecao)`
- **Interpelação:** A prova trata qualquer exceção lançada por `g.planejar` como confirmação do escape E56 (`CONFIRMADO | E56 | <causa>`). O defeito E56 consiste especificamente no fato de que `planejar` lança exceção não tratada ao normalizar caminhos fora do formato canônico (ex.: `./provas/so_isto.py`). Se `g.planejar` falhar por `KeyError`, `TypeError` por divergência de assinatura, ou erro de import interno, a prova afirma que E56 foi confirmado mesmo que a causa nada tenha a ver com normalização de caminho.
- **O que a reprodução deve testar:** Executar `provas/aceitacao_e56_e57.py` contra um mock de `g.planejar` que lança uma exceção espúria (ex.: `AttributeError('mock falhou')` ou `KeyError`) e provar que o teste rotula erroneamente o escape como confirmado, mascarando uma falha de ambiente ou de contrato como o defeito E56.

#### 3. Acoplamento de E57 à execução de E56 e ausência de tratamento de exceção crua
- **Evidência:** `RESULTADO DA MUSE::plano.lacunas[0].problema#plano,rec=g.planejar(P57). CONFIRMADO se plano nao e None e rec == []; senao NAO CONFIRMADO.`
- **Interpelação:** Para E57, o script chama `plano, rec = g.planejar(P57)` sem bloco de proteção de exceção. Se a governanta estiver em estado com o defeito E56 ativo (ou se `planejar` levantar qualquer exceção não tratada ao processar `P57`), o processo quebra antes de imprimir qualquer veredito para E57. Como consequência, o teste `test_aceitacao_E57` falha com quebra de subprocesso/ausência de linha em vez de diagnosticar o estado de E57. Além disso, se `rec != []` por um erro não relacionado a `campo_inventado`, a prova reporta `NAO CONFIRMADO`, falseando o veredito de que o campo foi validado.
- **O que a reprodução deve testar:** Simular uma implementação onde `g.planejar` levanta uma exceção durante a chamada de `P57` e verificar se o script quebra abruptamente impedindo a emissão de `NAO RODOU` ou `CONFIRMADO/NAO CONFIRMADO` para E57.

#### 4. O harness de teste ignora o código de saída do processo e permite falso verde
- **Evidência:** `RESULTADO DA MUSE::plano.lacunas[0].problema#subprocess.run([sys.executable,'-I','provas/aceitacao_e56_e57.py'], cwd=raiz, capture_output=True, text=True)`
- **Interpelação:** O script de prova sai com código `1` se algum escape se confirmar e `0` se nenhum se confirmar. No entanto, os testes unitários (`test_aceitacao_E56` e `test_aceitacao_E57`) não avaliam `result.returncode`. Se o script falhar por erro fatal que imprima no stdout antes de morrer com status code diferente de 0/1, ou se os dois escapes divergirem na intenção do exit code (ex.: E56 confirma e sai 1, mas o teste de E57 deveria esperar isolamento), o teste de unidade apenas varre linhas de texto soltas no stdout. 
- **O que a reprodução deve testar:** Chamar o teste com uma saída manipulada onde `result.returncode != 0` mas com a string `NAO CONFIRMADO` presente no stdout para demonstrar que a suite aprova um processo que retornou com erro inesperado.
