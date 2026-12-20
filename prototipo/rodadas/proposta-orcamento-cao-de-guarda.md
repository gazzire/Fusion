# Proposta: teto de orçamento no Cão de Guarda

Plantada pelo dono em 2026-12-20, para o ciclo atacar e julgar.
Nada aqui está aprovado: é proposta, e só entra se sobreviver ao
ataque com prova.

## O flanco

A semente declara teto de custo e teto de fichas, mas nenhuma
peça mede o consumo de verdade nem corta a rodada quando o teto
aperta. Teto sem medidor e sem corte é texto, não guardrail. É o
mesmo padrão que o tempo já resolveu com o Cão de Guarda.

## A evolução proposta, sem sétima peça

1. Declaração na origem: cada trabalho declara o próprio
   consumo na saída que já produz, neste formato fechado:

   "consumo": {
     "fichas_entrada": 0,
     "fichas_saida": 0,
     "chamadas": 1,
     "tempo_segundos": 12,
     "custo_usd": 0.0,
     "fonte": "governanta|gemini|claude"
   }

   A Governanta declara as fichas da resposta do modelo; o
   Gemini declara as chamadas que fez; o Claude declara o uso
   dele. Nenhuma escrita extra no meio da rodada. Declaração
   fora do formato conta como medição ausente.

2. Escritor único no estado: no fechamento da rodada, o
   trabalho de ataque, que já atualiza o arquivo de estado, lê
   as declarações disponíveis da rodada, soma ao histórico e
   grava três campos:

   - fichas_acumuladas
   - custo_acumulado_usd
   - status_medicao: "ok" ou "medicao_ausente"

   Falha visível: se o bloco de consumo faltar ou vier
   malformado, o fechamento não assume zero em silêncio. Grava
   "medicao_ausente" e segue a rodada registrando a lacuna.

3. Corte leve no Cão de Guarda: no mesmo ciclo de leitura do
   estado em que já confere o teto de tempo, o vigia adiciona
   duas conferências simples:

   - Se fichas acumuladas maior ou igual ao teto de fichas, ou
     custo acumulado maior ou igual ao teto de custo: cancela o
     que estiver rodando e declara parada por orçamento,
     nomeando o teto, o acumulado e a rodada.
   - Se o estado da medição for "medicao_ausente": registra o
     alerta de medição ausente no veredito, sem derrubar a vigia
     de tempo.

   Honestidade da fase atual: o Claude roda por assinatura, o
   Gemini está no plano gratuito e a Governanta usa modelos
   gratuitos. O campo de custo entra como zero ou nulo, e o teto
   efetivo desta fase é fichas mais tempo. Quando entrar modelo
   pago no ciclo, o mesmo campo passa a contar dinheiro sem
   mudar o dono do medidor.

4. Falha visível: rodada que fecha sem declaração de consumo
   fecha declarando medição ausente. O vigia nunca lê ausência
   como zero nem aprova em silêncio. A vigia de tempo continua
   intacta mesmo se o medidor quebrar.

## O que o ciclo precisa decidir

- A unidade do teto nesta fase: fichas e tempo bastam enquanto
  todos os modelos forem gratuitos ou por assinatura?
- O corte por orçamento pausa a semente até decisão do dono,
  ou só barra a próxima rodada?
- Consumo declarado errado é escape da peça que declarou, com
  reprodução exigida como qualquer outro?

## Fora de escopo nesta primeira entrega

- Não integra interface de faturamento externa de provedores:
  só biblioteca padrão lendo os registros que o ciclo já produz.
- Não altera a frequência nem o diagnóstico do agendamento
  automático do Cão de Guarda.
- Não mexe na porta do Porteiro nem nas propostas de escopo
  positivo ou Segurança.

## Vetores que o ataque deve tentar

- Valor negativo ou não numérico: um trabalho declarar fichas
  negativas ou texto no lugar de número para reduzir o
  acumulado.
- Subnotificação silenciosa: um trabalho omitir o bloco de
  consumo para a rodada parecer gratuita e nunca bater o teto.
- Sobrescrita em vez de soma: o fechamento substituir o
  acumulado pelo valor da última rodada em vez de acumular
  sobre o total da semente.
- Teto vazio ou ausente: teto não declarado ou zero tratado
  como sem limite, em vez de recusa ou alerta explícito.
- Acoplamento fatal: erro ao ler o estado da medição quebrando
  a conferência de tempo que já funciona no Cão de Guarda.

## Critério de aceitação desta proposta

Testes com a biblioteca padrão provando:

1. Soma correta de vários trabalhos no fechamento, sem
   sobrescrita.
2. Recusa de valores negativos ou inválidos no bloco de
   consumo.
3. Marcação explícita de medição ausente quando um trabalho
   omite o consumo.
4. Corte imediato no Cão de Guarda ao atingir o teto de fichas
   ou o teto de custo.
5. Independência total da vigia de tempo quando a medição de
   custo e fichas está ausente ou inválida.
