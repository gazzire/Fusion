![Gift FUSION](capa-fusion.gif)

# Gift FUSION

**Você descreve a ideia. Uma inteligência constrói, outra tenta quebrar, e o computador decide rodando os testes.**

Inteligência artificial erra quando trabalha sozinha e sem conferência. Aqui, quem constrói não aprova o próprio trabalho: os testes são escritos por outra inteligência, de outra família, que não vê o código. Só sai como pronto o que passou nos testes de verdade.

Gratuito e de código aberto, licença MIT. Um presente para todo usuário do GitHub.

## Como funciona

1. **Você descreve a ideia** em frases simples. A Gift FUSION devolve o que ficou confirmado, inferido, pendente e em conflito. Nada é construído antes da sua aprovação.
2. **Uma inteligência constrói** o programa.
3. **Outra, de outra família, escreve testes para quebrar**, só pela especificação.
4. **O computador roda os testes** e usa o programa pelo menu, inclusive com o arquivo de dados estragado. Se algo falha, volta para a construção, no máximo três vezes.
5. **Você recebe** o programa, os testes e um relatório com o resultado e o consumo medido. E a Gift FUSION desliga.

Ela liga quando você dá o start e termina sozinha. Sem start, nada roda.

## Como usar pelo GitHub, sem instalar nada

1. No seu repositório, crie o arquivo `.github/workflows/fusion.yml` com o conteúdo de [fluxo.yml](gift_fusion/fluxo.yml).
2. Em **Settings, Secrets and variables, Actions**, crie as chaves que você tiver, de pelo menos duas famílias (tabela abaixo).
3. Em **Actions, Gift FUSION, Run workflow**, escreva a ideia e dê o start.

O programa fica num ramo novo, `fusion/<nome>`, e o relatório aparece na própria execução. Por esse caminho a especificação é aprovada automaticamente; para aprovar antes, use o terminal.

## Como usar no terminal

Precisa de Python 3.11 ou mais novo.

```
pip install "git+https://github.com/gazzire/fusion@main"
fusion
```

O comando `fusion` pergunta a ideia, mostra a especificação e espera o seu sim. `fusion --help` mostra o resto, e `fusion instalar` põe o botão de start no repositório da pasta atual.

O pacote publicado no PyPI (`pip install gift-fusion`) ainda é uma versão anterior, sem este processo.

## As chaves são suas

| Nome da chave | Família | Onde criar |
|---|---|---|
| `GROQ_API_KEY` | OpenAI (modelo aberto) | [console.groq.com](https://console.groq.com/keys) |
| `GEMINI_API_KEY` | Google | [aistudio.google.com](https://aistudio.google.com/apikey) |
| `OPENROUTER_API_KEY` | várias, só modelos gratuitos | [openrouter.ai](https://openrouter.ai/keys) |
| `MISTRAL_API_KEY` | Mistral | [console.mistral.ai](https://console.mistral.ai/) |
| `CLAUDE_CODE_OAUTH_TOKEN` | Anthropic, pela sua assinatura do Claude | comando `claude setup-token` |

As chaves ficam no seu ambiente ou nos segredos do seu repositório, nunca no código. O programa gerado roda sem acesso a elas. Os limites gratuitos são de cada provedor: quando um recusa, a Gift FUSION tenta o próximo; se ninguém responde, ela para e diz.

## O que ela diz no fim

- **pronto**: passou em todos os testes, e os testes sabem distinguir o programa de um programa vazio.
- **reprovado**: ainda falhava depois de três correções. O relatório mostra onde.
- **sem_prova**: faltou inteligência disponível ou os testes eram fracos. Nunca é apresentado como pronto.

## Limites de hoje

- Cria programas em Python de um arquivo só, com menu no terminal e dados guardados no computador. Site e aplicativo de celular ainda não.
- Passar nos testes não garante programa sem defeito. Use antes de confiar dados importantes a ele.

## Skills que vêm com o app

Métodos curtos, em passos, com origem e licença. As que combinam com a ideia vão para quem constrói.

```
fusion skills                      # lista todas
fusion skills "app com login"      # mostra as que servem à sua ideia
fusion skills --atualizar          # baixa as novas
```

## Projetos irmãos

[Auditoria Sentinela](https://github.com/gazzire/auditoria-sentinela), [Anti Surto](https://github.com/gazzire/anti-surto) e [Conexão Viva](https://github.com/gazzire/conexao-viva) conferem o que uma inteligência afirma em texto. A Gift FUSION confere programa, rodando. São independentes; aqui a Sentinela confere, a cada mudança, que o relatório de entrega só afirma o que foi medido.

O processo anterior está guardado em [arquivo-2026-12-22-main](https://github.com/gazzire/fusion/tree/arquivo-2026-12-22-main) e [arquivo-2026-12-22-semente](https://github.com/gazzire/fusion/tree/arquivo-2026-12-22-semente).
