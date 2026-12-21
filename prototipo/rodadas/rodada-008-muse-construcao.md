# Rodada 008 | Muse | Construcao da correcao E10 a E13

Executora: muse1, pela ponte automatica. Tomada registrada no ramo antes da construcao em `prototipo/rodadas/tomada-rodada-008-corrigir-e10-a-e13.json`.

## O que o pacote pedia

Corrigir os quatro escapes reproduzidos pelo ataque do Claude da rodada 008:

- E10: consenso com `concorda` em texto (`'false'`, `'nao'`) abria `pronto_para_o_dono` por veracidade no motor, e os adaptadores so faziam `setdefault`.
- E11: `muse_estado` apagava o resultado da Muse antes de validar a forma, e a entrega se perdia.
- E12: `disputas.py` truncava o registro permanente ao gravar texto com substituto isolado.
- E13: o resultado da rodada 007 citava arquivo fora do registro.

## O que foi construido

- Forma fechada do consenso em `prototipo/adaptadores/base.py:82`: `concorda` so vale se for exatamente o booleano `True`; qualquer outro valor conta como nao concorda, e divergencia vazia vira `forma invalida de concorda: <valor>`. `exigir_objeto` em `prototipo/adaptadores/base.py:103` transforma resultado que nao e objeto em `ErroAdaptador`.
- Forma aplicada nos tres adaptadores reais: `prototipo/adaptadores/claude_api.py:136`, `prototipo/adaptadores/gemini_api.py:115` e `prototipo/adaptadores/muse_estado.py:110`.
- Portao do motor: ataque validado em `prototipo/motor.py:202`, revisao final em `prototipo/motor.py:245` e `prototipo/motor.py:271`, consenso em `prototipo/motor.py:293`, portao com `is True` em `prototipo/motor.py:298`. Reproducao em texto nao vazio segue contando como escape.
- `muse_estado` valida a forma antes de apagar: JSON invalido, texto nao utf-8 ou valor que nao e objeto levanta `ErroAdaptador` e o arquivo permanece; conteudo valido e normalizado em `prototipo/adaptadores/muse_estado.py:68` e os dados do pacote em `prototipo/adaptadores/muse_estado.py:77`. Limite residual declarado no resultado: o apagamento acontece depois da validacao, mas antes do registro no diario, porque o contrato atual do diario nao oferece gancho para apagar so depois do registro.
- `disputas.py` com normalizacao duplicada em `prototipo/disputas.py:25` e gravacao atomica em `prototipo/disputas.py:86`, com troca por `os.replace` em `prototipo/disputas.py:103`. Falha no meio da gravacao deixa o registro antigo intacto.
- `prototipo/configuracao.py` versionado neste registro, junto com o teste dele, sem alterar o resultado da rodada 007. Teste novo de citacoes em `testes/test_forma_consenso_008.py:246`.
- Juiz da integracao continua com o ataque 008 em `.github/workflows/claude-ataca.yml:76`, sem guarda de existencia, e `testes/test_interpelacao_gemini.py:611` exigindo os ataques 002 a 008.
- Disputas 17, 18, 19 e 20 fechadas com a reproducao citada e dissenso sobre a calibragem do item Q8.

## Prova

- Suite versionada: `Ran 67 tests`, OK (eram 51; 14 novos e 2 do teste de configuracao versionado).
- Os 14 testes novos quebram no codigo anterior: 6 falhas e 7 erros.
- Ataques 002 a 007 com saida zero na copia registrada com historico completo.
- Ataque 008: Q1, Q2, Q3 e Q4 NAO CONFIRMADO apos a correcao (os quatro CONFIRMADO antes dela, na mesma copia). Q8 CONFIRMADO apenas pela contagem fixa de 51 contra os 67 testes atuais: dissenso declarado, correcao da calibragem cabe ao Claude. Codigo de saida 1 somente por Q8.

## Estado do ciclo

`aguardando_ataque_claude`. Ninguem aprova o proprio trabalho: esta correcao nao se declara pronta para o dono.
