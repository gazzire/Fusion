# Modelos de passagem do FUSION

Formatos fixos por papel, melhoria vinda do MetaGPT e do CrewAI.
Cada rodada comeca exatamente onde a anterior terminou: quem
entrega usa o modelo do seu papel, sem conversa solta.

## Ficha de papel

Cada papel tem objetivo e limite escritos:

- Claude, quem pensa: desenha, ataca com reproducao executavel,
  revisao final. Limite: nao constroi, nao funde, nao aprova o
  proprio trabalho.
- Muse, quem executa: constroi, testa, verifica na fonte, ataca
  com prova. Limite: nao funde, nao aprova o proprio trabalho.
- Gemini, quem interpela: perguntas e objecoes com evidencia.
  Limite: nao aprova, nao constroi, nao funde.
- Sentinela e Integracao Continua, terceiro voto: julgam com
  evidencia e reproducao executada. Limite: nao constroem.

## Modelo: analise independente

Gravada antes de ler o trabalho do outro papel, melhoria vinda
do agent-arena. Sem ancora, sem concordancia por leitura previa.

```
# Analise independente, rodada <numero>, papel <papel>
Invariantes tocadas: ...
Leitura propria da construcao: ...
Onde a prova pode ser fraca: ...
O que uma reproducao deveria testar: ...
```

## Modelo: interpelacao do Gemini

```
# Interpelacao do Gemini, rodada <numero>
Objecao 1: <afirmacao> | evidencia: <arquivo>:<linha>
Objecao 2: <afirmacao> | evidencia: <arquivo>:<linha>
Pergunta que a reproducao precisa responder: ...
```

## Modelo: ataque do Claude

```
# Ataque, rodada <numero>
Invariantes primeiro: ...
Analise independente: <arquivo da analise>
Objecoes do Gemini enfrentadas: <numero, confirmada ou nao, com reproducao>
Falhas com reproducao executavel: <arquivo do ataque, saida>
Ausencia de falha reproduzida: <declaracao explicita, se for o caso>
Voto: ...
Disputas abertas ou fechadas: <numeros no registro de disputas>
```

## Modelo: resultado da Muse

```
{
  "tarefa": "...",
  "construido": ["..."],
  "prova": {"testes": "...", "ataque": "..."},
  "disputas": {"abertas": [], "fechadas": []},
  "estado": "..."
}
```

## Modelo: sintese da rodada

Melhoria vinda do Agora: a discordancia ensina, e o aprendizado
vira regra permanente do processo.

```
# Sintese, rodada <numero>
O que a divergencia ensinou: ...
Regra permanente nova: <regra curta, gravada no desenho>
Disputas estacionadas e motivo: ...
```

## Parada proposta

Melhoria vinda do AutoGen: qualquer papel pode propor parar,
declarando o motivo. A parada so vale com confirmacao do
terceiro voto com evidencia. Sem confirmacao, o ciclo continua
ate as duas rodadas limpas ou o teto da semente.
