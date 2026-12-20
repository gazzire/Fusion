# Proposta: Segurança, a sexta peça (exposição)

Plantada pelo dono em 2026-12-20, para o ciclo atacar e julgar
depois do veredito do escopo positivo. Nada aqui está aprovado:
é proposta, e só entra se sobreviver ao ataque com prova.

## Missão única

Cuidar de credenciais, permissões mínimas e exposição externa.
Nenhuma chave, ficha de acesso ou dado sensível entra no
repositório, vaza em registro ou roda com permissão acima do
necessário.

## Fronteira rígida, sem sobreposição

- Porteiro: nascimento e território. Origem da execução, zero
  cartão, registro de escrita e escopo positivo de arquivos.
- Sentinela: conteúdo e verdade. Testes, contratos e prova das
  afirmações.
- Segurança: segredos e superfície de exposição. Nunca julga
  lógica nem confere origem de gravação. Nunca vira segunda
  porta.

## Nascimento enxuto: só os buracos que a plataforma não cobre

A plataforma já varre segredos no envio e mascara valores
conhecidos nos registros. O Segurança cobre os três lugares
onde ninguém está olhando:

1. Saídas gravadas pelo próprio ciclo: diário, resultado e
   resumo de rodada passam por mascaramento antes de persistir.
   Padrão de segredo detectado vira marca de mascarado com o
   tipo, nunca com o valor.

2. Auditoria de permissão mínima dos fluxos: recusa permissão
   total de escrita e escrita de conteúdo fora do trabalho da
   porta única. Arquivo ilegível declara não verificado, nunca
   aprova em silêncio.

3. Recusa pré-registro no Porteiro: escrita com padrão de
   segredo é recusada antes do registro, com incidente declarado
   no veredito da rodada nomeando arquivo, linha e tipo do
   padrão, com identificação truncada. Nunca o valor.

## Dívida declarada, com dono na fila do ciclo

Segredo ofuscado (codificado ou invertido) e segredo
fragmentado em partes não são pegos por varredura de padrão sem
falso positivo em massa. Entram como dívida rastreada, no mesmo
padrão das dívidas do Porteiro: declaradas, com dono, nunca
desculpa permanente.

## Vetores que o ataque deve tentar

- Vazamento indireto em exceção: registro de erro de biblioteca
  imprimindo o cabeçalho de autorização.
- Permissão total escondida em âncora de arquivo de fluxo ou em
  fluxo reutilizável.
- Eco no próprio relatório: a peça vazando o segredo ao montar
  a mensagem de erro.
- Segredo em arquivo permitido pelo escopo, para provar que
  território certo não dispensa a conferência de exposição.

## Critério de aceitação desta proposta

Módulo novo no núcleo, só com a biblioteca padrão, e testes
provando: recusa de segredo em escrita proposta; recusa de
arquivo de credencial; recusa de permissão total e de permissão
ausente; mascaramento de saída gravada; e a prova central, a
mensagem de erro e o relatório nunca contêm o valor do segredo.
Nenhuma mudança nos papéis das outras cinco peças.
