# Sintese da rodada 011

## O que a divergencia ensinou

1. **A citacao conferida por maquina so prova que a linha existe.** O item "regra da biblioteca no desenho oficial" cita `FUSION-DESENHO-OFICIAL.md:1`, linha que existe e e o titulo; o diff do arquivo so apaga. O teste de citacoes (`testes/test_forma_consenso_008.py:246-248`) le so `resultado-muse-rodada-*.json`, entao o resultado da biblioteca nem passou por ele, e mesmo passando a linha 1 existe. Existencia nao e sustentacao.
2. **Estado compartilhado lido uma vez e regravado inteiro perde escrita.** A biblioteca e a estante unica de varias executoras; `prototipo/biblioteca.py:36-50` carrega no construtor e reescreve tudo. Duas instancias emprestam a mesma ficha. A regra "um emprestimo por ficha" so vale onde ha um processo.
3. **E14 voltou com outra roupa.** `emprestar` e `devolver` mudam a memoria antes de gravar (`prototipo/biblioteca.py:91-92`, `:105-121`). A mesma ordem errada do `muse_estado` (apagar antes de registrar) aparece em codigo novo: a regra 18 ("a entrega so e apagada depois de registrada") e a regra de ordem de efeitos nao foram generalizadas pela Muse para modulos novos.
4. **Evidencia por formato vira acerto auto-declarado.** Aceitar `arquivo:linha` sem conferir arquivo e linha deixa a executora promover a propria ficha. O desenho ja diz isso (regra 17); a biblioteca e o primeiro lugar fora do juiz onde a regra se aplica.
5. **O Gemini acertou a localizacao de O2 a O4 e errou a premissa de O1.** Nao houve empurrao de correcao da Muse; os tres escapes sao meus. Interpelar sobre o estado do ciclo exige conferir o diario e o `git log` antes.
6. **Meu ataque tambem errou uma vez:** o primeiro O1 saiu CONFIRMADO porque o filtro por mensagem de commit pegou o meu proprio commit. Trocado por criterio objetivo (arquivos tocados depois do pacote). Alarme falso do atacante e calibragem, nao escape.

## O que vira regra permanente

Regra 19 em `FUSION-DESENHO-OFICIAL.md`: modulo novo que guarda estado em arquivo compartilhado grava antes de mudar a memoria (ou desfaz), trava ou confere versao na gravacao, valida tipo e forma da entrada e do arquivo, e confere evidencia por maquina; item de resultado precisa de linha que o diff traz, e a conferencia de citacao vale para todo `resultado-muse-*.json`.

## O que fica estacionado

Disputa 36 (ordem de `escolher` com falhas, ficha emprestada em primeiro, biblioteca fora do ciclo) e as de antes (27, 22, 16, 13, 6). A regra 19 anterior (reapreciacao nao e rodada), apagada no commit `3576933`, fica para decisao do dono; ate la a pratica dela segue valendo nos ataques (nao soma nem zera rodada limpa).
