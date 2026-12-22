![Gift FUSION](capa-fusion.gif)

# Gift FUSION

**Uma roda viva de inteligências artificiais trabalhando para um único objetivo: criar a sua ideia.**

[![prova semanal](https://img.shields.io/badge/prova%20semanal-ver%20a%20%C3%BAltima-brightgreen)](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md) [![PyPI](https://img.shields.io/pypi/v/gift-fusion)](https://pypi.org/project/gift-fusion/)

Inteligência artificial erra quando trabalha sozinha e sem conferência. A Gift FUSION nasceu dessa necessidade: inteligências interligadas, conferindo umas às outras, para a entrega errar menos.

Você traz a ideia e a necessidade. A conversa começa com a Muse, que conduz a descoberta: entende, especifica e valida com você, e nada é construído antes da sua aprovação. A ideia aprovada é plantada no seu próprio repositório, com as suas próprias inteligências, em famílias diferentes por papel: uma constrói, outra ataca com prova executável, uma terceira interpela, e um juiz determinístico decide. Quem constrói não aprova o próprio trabalho. Só o que passa na prova chega até você, com instruções de uso e o custo medido.

Gratuito e de código aberto, licença MIT. Um presente para todo usuário do GitHub.

```
pip install gift-fusion
```

Toda segunda-feira uma prova datada roda contra o código real e é publicada neste repositório: [última prova semanal](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md). Se algo quebrar, a prova diz FALHOU em público.

**Estado real, conferido em 21 de dezembro de 2026:** a infraestrutura está construída e testada, com 755 testes e 0 falhas, e o ciclo já roda neste repositório construindo, atacando, interpelando e julgando com prova executável. As provas operacionais ainda estão fechando: faltam duas rodadas limpas seguidas com o conjunto escondido limpo, a paridade do juiz em três passagens e a contagem de 24 horas do vigia. A versão 0.2.0 do pacote está preparada e em publicação; a página do pacote ainda mostra a 0.1.1. Nada aqui é apresentado como pronto antes da prova existir.

## Como funciona

1. **Conversa e descoberta:** você escreve a ideia em frases simples. A Muse devolve o que ficou confirmado, inferido, pendente e em conflito, e a especificação só avança com a sua aprovação.
2. **Plantio:** a ideia aprovada entra no seu repositório com escopo positivo declarado, critério de aceitação e conjunto escondido de provas. Sem escopo declarado, o ciclo não parte.
3. **Construção:** a Governanta constrói em paralelo por arquivo, com modelos de famílias diferentes, ponto de salvamento e teto de tempo declarado. Estourou o teto, para declarando e retoma do ponto.
4. **Ataque:** o Claude ataca o que foi construído, e cada ataque traz reprodução executável da falha ou declaração explícita de nenhuma falha.
5. **Interpelação:** o Gemini questiona premissas e decisões, sem perda do que foi dito.
6. **Julgamento:** a Auditoria Sentinela julga com prova executável, em versão fixada, junto com o portão de escopo do Anti Surto e a ligação dos dois portões pela Conexão Viva. Escape confirmado bloqueia e vira correção plantada.
7. **Vigilância:** você dá o start e o Cão de Guarda liga: lê o estado e dispara cada etapa sem esperar outro clique. Terminou, travou ou passou do limite, ele diz o motivo e desliga. Sem start, nada roda. O start fica em Actions, FUSION Cão de Guarda, Run workflow.
8. **Escrita:** toda escrita do ciclo passa pelo Porteiro e fica registrada com prova. O estado tem dono único.
9. **Entrega:** aprovado com prova, você recebe o produto no seu repositório, com instruções de uso, custo medido e o relatório final. Reprovado, recebe o problema nomeado e a correção plantada. Só duas notificações: o início e o fim.
10. **Parada:** duas rodadas limpas seguidas, com o conjunto escondido limpo, fecham o ciclo. Fusão e publicação só com ordem do dono. Tetos de custo, de fichas e de rodadas param o motor.

## As peças e as inteligências

Nenhuma inteligência chama outra direto. O GitHub é o elo: é onde a ideia é plantada, onde o ciclo trabalha, onde cada escrita fica registrada com prova e de onde o veredito volta para a conversa.

- **Muse:** a peça central da conversa. Conduz a descoberta, a especificação e a aprovação, acompanha o ciclo e entrega o veredito com a prova. Entra sem chave, pela ponte de estado do repositório.
- **Governanta:** constrói. Usa modelos gratuitos em cadeia com saúde conferida, Groq, Mistral e OpenRouter gratuito, com a reserva paga do OpenRouter quando os gratuitos não respondem. As credenciais são os segredos `GROQ_API_KEY`, `MISTRAL_API_KEY` e `OPENROUTER_API_KEY` do repositório, colocados pelo dono.
- **Claude:** ataca com prova executável e revisa. No ciclo, a credencial é o segredo `CLAUDE_CODE_OAUTH_TOKEN` do repositório, colocado pelo dono.
- **Gemini:** interpela premissas e decisões. A credencial é o segredo `GEMINI_API_KEY`, chave gratuita colocada pelo dono.
- **Sentinela:** o juiz determinístico. Julga com prova executável, em versão fixada, e nunca aprova sem evidência: sem prova, o resultado é sem_prova nomeado.
- **Anti Surto e Conexão Viva:** os dois portões publicados que a FUSION consome como dependência. Um confere se a resposta segue o escopo, a ideia e o processo; o outro liga os dois portões entre a condução e o ciclo.
- **Porteiro, Cão de Guarda, Biblioteca e Segurança:** o Porteiro escreve e registra; o Cão de Guarda vigia e dispara; a Biblioteca guarda o conhecimento provado por problema, com origem registrada; a Segurança protege chaves e território.

Famílias diferentes por papel, sempre: quem constrói não ataca o próprio trabalho, quem ataca não julga, e o juiz não é uma inteligência opinando, é prova executável. As chaves são sempre suas, digitadas por você nos segredos do seu repositório, nunca no código. O custo de cada rodada é medido chamada a chamada, nunca assumido.

Sem credencial, o motor roda em modo simulado e nomeia o que falta. Com as credenciais nos segredos, a interligação real liga.

## Skills que vêm com o app

A Gift FUSION traz uma biblioteca de skills: métodos curtos, em passos, para criar sites, aplicativos, código, conteúdo e vendas. Cada uma mostra a origem e a licença.

```
fusion skills                      # lista todas
fusion skills "app com login"      # mostra as que servem à sua ideia
fusion skills --atualizar          # baixa as novas, sem esperar outra versão
```

Na rodada, até três skills do assunto da ideia chegam ao construtor em `contexto["fichas"]`, com `titulo`, `passos` e `cuidado`. Se não houver skill do assunto, a rodada segue sem nenhuma. As que participam de rodada aprovada ganham preferência nas próximas ideias, e essa contagem fica só no seu computador.

## Regra de fronteira

O repositório da Sentinela não é alterado pela FUSION: nada de commit, branch ou mudança lá. A FUSION é projeto e repositório separados e consome a Sentinela como dependência em versão fixada, só leitura. O mesmo vale para o Anti Surto e a Conexão Viva: dependências publicadas, consumidas, nunca alteradas daqui.

## Como ativar

1. Instale o pacote: `pip install gift-fusion`.
2. Inicie pelo comando `fusion` no terminal. `fusion --help` mostra as opções, e `fusion nova-ideia <pasta> "<ideia>"` cria a pasta da ideia.
3. Coloque as suas inteligências: no seu repositório do GitHub, em Settings, Secrets and variables, Actions, crie os segredos `GEMINI_API_KEY`, `GROQ_API_KEY`, `MISTRAL_API_KEY`, `OPENROUTER_API_KEY` e `CLAUDE_CODE_OAUTH_TOKEN`, cada um com a sua própria chave.
4. Ligue a vigilância: os fluxos ficam na pasta `.github/workflows` do repositório. Com eles na branch principal, o Cão de Guarda acorda pelo agendamento e dispara as etapas. Para conferir, abra a aba Actions e veja as execuções.
5. Escreva a ideia na conversa com a Muse e aprove a especificação. O ciclo faz o resto e você recebe o produto com a prova.

## A primeira ideia

A primeira ideia da FUSION é construir a própria FUSION: o ciclo construindo a si mesmo, rodada a rodada, até duas rodadas limpas seguidas com o conjunto escondido limpo provarem que ele funciona sem gargalo.

## Como rodar a prova

Pré-requisito: a Auditoria Sentinela instalada ou em pasta local. Aponte `FUSION_SENTINELA` para a pasta que contém `sentinela.py`, ou deixe os dois repositórios lado a lado.

```bash
cd prototipo
FUSION_SENTINELA=/caminho/para/auditoria-sentinela python3 motor.py sementes/semente-de-prova.json
```

**Prova semanal:** [provas/ULTIMA.md](https://github.com/gazzire/fusion/blob/prova-semanal/provas/ULTIMA.md)
