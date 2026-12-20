# Desenvolvimento ordenado: migração das citações para evidência por símbolo

Ordem do dono, registrada em dezenove de dezembro de dois mil e vinte e seis. Este documento é a ordem de desenvolvimento; quem executa é o ciclo, e quem julga é o juiz determinístico com a Sentinela fixada. Ninguém aprova o próprio trabalho.

## O que construir

1. Migrar todas as citações de evidência dos ataques ativos, do formato antigo arquivo:linha para o formato novo arquivo::simbolo#impressao, usando o módulo kernel/evidence.py já fundido no ramo.
2. O registro de disputas passa a aceitar os dois formatos durante a migração, conferindo o formato novo com verify_evidence e o antigo com a linha dentro do intervalo do símbolo.
3. Cada ataque migrado prova imunidade a deslocamento de linha: linhas em branco e comentários no topo do arquivo alvo não mudam o veredito.
4. Símbolo duplicado no mesmo arquivo reprova com AMBIGUIDADE declarada, nunca com escolha silenciosa.
5. O formato antigo só aposenta quando os ataques de zero dois a dezesseis baterem cem por cento no formato novo, com o juiz verde na passagem completa.

## Critério de aprovação

- Passagem completa do juiz com o mesmo veredito de antes da migração em todos os ataques ativos.
- Nenhuma citação por número de linha restante nos ataques migrados.
- Registro de disputas recusando evidência de arquivo inexistente e de símbolo inexistente.
- Testes novos cobrindo deslocamento de linha, duplicidade e constante de módulo.

## Fora deste desenvolvimento

Cache da passagem e desacoplamento dos ataques dependentes entram no desenvolvimento seguinte, com prova de paridade própria.
