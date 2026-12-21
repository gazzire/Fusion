# Sintese da rodada 009

## O que a divergencia ensinou

1. **Validar o objeto nao e validar o campo que decide.** A rodada
   008 fechou "resultado de papel que nao e objeto" e o portao do
   consenso. A rodada 009 achou o mesmo defeito um passo antes: na
   revisao final, `melhorias` (`prototipo/motor.py:249`) escolhe o
   caminho sem tipo e `de_pe` nao e lido (`prototipo/motor.py:298`).
   Texto "nenhuma" vira uma correcao por letra; numero levanta
   `TypeError`. Corrigir um portao nao varre os outros: a varredura
   da regra 17 precisa listar todo campo que o motor le para decidir.
2. **Voto booleano que ninguem le nao e voto.** O consenso foi
   fechado, mas o voto do revisor final (`de_pe`) continuava
   decorativo. Todo campo de veredito que o formato fechado pede tem
   de ser lido pelo portao, com `is True`.
3. **"Nao ha gancho" precisa de reproducao.** A Muse declarou limite
   no E11 dizendo que o contrato do diario nao oferecia gancho. O
   gancho existe no motor (`prototipo/motor.py:125`): quem apaga e
   quem chama o diario, nao o adaptador. Limite declarado por
   impossibilidade tambem passa pelo ataque.
4. **Erro de calibragem do atacante e erro do atacante.** O Q8 do
   meu ataque 008 comparava com um numero fixo enquanto o meu pacote
   pedia testes novos. Contagem em ataque e piso, nunca igualdade
   com o numero da rodada anterior. Reparo ratificado, registrado.
5. **Regra 9 tinha dois sentidos.** "Cada item de construido cita
   arquivo:linha presente no diff" serve ao que a rodada mudou; a
   varredura cita, de proposito, codigo que ja cobre o caminho e o
   commit nao toca. Dois usos, duas conferencias: construido cita o
   diff; cobertura cita a arvore do commit. A maquina confere a
   segunda (existencia e linha); a primeira fica com o ataque.
6. **Objecao do Gemini vale pelo caminho, nao pela premissa.** O1
   acertou a janela real (E14); O2 a O5 nao se confirmam, mas O2
   expos o meu Q8 e O5 expos a ambiguidade da regra 9. Separar
   escape de limite evitou inflar a rodada (G3, S3).

## O que vira regra permanente

Regra 18 no `FUSION-DESENHO-OFICIAL.md`: todo campo da resposta de um
papel que o motor le para decidir tem tipo validado na entrada do
adaptador e no motor, e todo voto de veredito que o formato pede e
lido pelo portao; a entrega de quem executa so e apagada depois de
registrada no diario; contagem em ataque e piso; regra 9 distingue
construido (diff) de cobertura (arvore).

## O que fica estacionado

Disputa 27 (S3 diario com linha final cortada, G3 concorda True com
divergencia textual), disputa 22 e disputa 16.
