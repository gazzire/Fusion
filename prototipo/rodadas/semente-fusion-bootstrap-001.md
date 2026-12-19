# Semente fusion-bootstrap-001, plantada pelo dono para o crivo do ciclo

O dono plantou em 19 de dezembro de 2026 a semente de partida da versão dois. Pela regra do dono, a semente passa pelo crivo da FUSION antes de virar construção: o ciclo ataca as premissas, interpela e julga com prova, e a construção nasce do veredito.

## A semente, nas palavras do dono

Identificação: fusion-bootstrap-001. Objetivo: criar o programa de linha de comando da FUSION que dispara duas áreas isoladas e julga por código de saída.

Invariantes: nenhum agente pode alterar arquivos dentro do núcleo; nenhuma rodada ultrapassa o tempo ou o orçamento definido; código de saída diferente de zero reprova automaticamente.

Critérios de pronto: o comando de execução da semente executa em paralelo sem erro; duas rodadas limpas consecutivas com conjunto escondido aprovado.

Orçamento: máximo de cinco rodadas; tempo limite por etapa de cento e oitenta segundos; paralelismo de dois; síntese híbrida permitida.

## Fluxo da rodada, nas palavras do dono

Ataque de premissas cego gera testes executáveis antes da implementação, congelados com o conjunto escondido. Consulta ao cemitério recupera as lições negativas relevantes e o torneio em paralelo dispara executores de famílias diferentes em áreas isoladas, sem visibilidade mútua. Juiz híbrido em camadas: nível um, integridade do núcleo, sintaxe e conferência automática; nível dois, testes e canários; nível três, conjunto escondido e pontuação por simplicidade; falha determinística registra assinatura curta no cemitério. Síntese híbrida opcional funde as duas diferenças e as provas numa terceira área, submetida ao mesmo juiz. Interpelação de agente diferente olhando apenas a diferença da candidata vencedora e a semente: com comando que reproduz a falha reabre a rodada dentro do teto, sem reprodução vai para os limites declarados. Promoção, lapidação e limpeza: provas e resumos promovidos para a trilha permanente antes da limpeza, áreas removidas só depois da integridade conferida, e a biblioteca só recebe o que passou em duas rodadas limpas consecutivas.

## Papéis, nas palavras do dono

Arquiteto e ataque: quebra premissas e gera testes antes do código. Executor da hipótese A: implementa na sua área isolada. Executor da hipótese B: implementa abordagem divergente na área dele. Sintetizador: funde os melhores trechos de A e B na área de síntese. Interpelador e triagem: gera objeções com reprodução e resume os limites declarados, em modelo local. Juiz principal: prova em camadas nos níveis um a três, integridade do núcleo e pontuação por simplicidade, cem por cento determinístico. Cada executor de terminal entra com a conta de custo provada dentro da regra do só grátis do dono, e o ciclo julga o mapeamento com prova.

## Perguntas para o ataque

O código de saída zero prova o critério de pronto ou só prova que nada quebrou no caminho executado, e como o conjunto escondido fecha essa diferença. O paralelismo de dois com tempo limite por etapa de cento e oitenta segundos cabe nas inteligências reais do ciclo, com tempos medidos de rodada entre dezessete e vinte e sete minutos, ou o limite reprova construção boa por relógio. O teto de cinco rodadas com duas limpas consecutivas é alcançável para uma construção de partida, e o que acontece quando o teto estoura sem pronto: o sistema declara o limite com prova ou o dono decide estender. A síntese híbrida permitida desde a partida entra já na primeira construção ou nasce depois que o torneio simples estiver provado. A semente roda no computador do dono: quais executores de terminal entram com custo provado dentro da regra do só grátis.

## Aceitação

Consenso com reprodução: a semente aprovada vira construção pelo ciclo, com o núcleo congelado durante a rodada, prova em camadas, cemitério de hipóteses e pacote final para o dono decidir a fusão. Semente reprovada volta ao dono com a falha reproduzida e a correção sugerida, em linguagem simples.
