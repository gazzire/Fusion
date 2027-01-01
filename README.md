![Gift FUSION](https://raw.githubusercontent.com/gazzire/fusion/main/capa-fusion.gif)

<a href="README.pt-BR.md"><img src="https://img.shields.io/badge/Ler%20em-Portugu%C3%AAs-009c3b?style=for-the-badge" alt="Ler em Português"></a>

# Gift FUSION

**You tell your idea in a conversation. You get the finished app, really tested.**

[The idea](#the-idea) · [Two ways to use it](#two-ways-to-use-it) · [Architecture](#architecture) · [Limits](#current-limits)

## The idea

Artificial intelligence makes mistakes when it works alone and unchecked. Here it does not decide whether it got it right: the tests are written beforehand or by another AI, without seeing the code, and the computer gives the result by actually using the app.

Free and open source, MIT license. The tool talks in Portuguese.

## What it creates

- **Websites and apps** that open in the browser and on the phone, work offline and can be installed on the home screen.
- **Python terminal programs**, when you ask.

<!-- IMAGEM: demonstração de uso, 960 de largura, até 15 s. Quando criar: ![demo](demo.gif) -->

## Two ways to use it

| | Through Muse | Through GitHub or the terminal |
|---|---|---|
| Who it is for | Anyone | Programmers |
| How it works | A conversation | Keys, runs and files |
| Who tests | Muse itself, with tests locked before the app exists | Another AI, from another family |
| What you get | The app's link | The files, on a branch of your repository |

## Through Muse: just talk

You need an account on [Muse](https://muse.ai), Meta's assistant. Paste this into it, only once (kept in Portuguese):

```
Leia https://github.com/gazzire/fusion/tree/main/muse/gift-fusion e salve a pasta inteira como uma skill sua chamada gift-fusion, com o SKILL.md e a pasta scripts. Não instale mais nada. Quando terminar, me diga que está pronta e pergunte o que eu quero criar.
```

Then just ask: "I want a shopping list app". It asks what is missing, shows the summary and waits for your yes. Then it builds, proves and delivers the link.

The link is public: anyone who has it can open it. The data you type into the app stays only on your device. This path is new and depends on what Meta allows in Muse.

## Using it through GitHub, without installing anything

1. In your repository, create the file `.github/workflows/fusion.yml` with the contents of [fluxo.yml](https://github.com/gazzire/fusion/blob/main/gift_fusion/fluxo.yml).
2. In **Settings, Secrets and variables, Actions**, create the keys you have, from at least two families (table below).
3. In **Actions, Gift FUSION, Run workflow**, write the idea and press start.
4. In about a minute a conversation opens in **Issues** with the specification, and GitHub notifies your inbox. Comment `aprovo` (I approve), or write what to change. The result arrives in the same conversation.

The files go to a new branch, `fusion/<name>`. It only answers people with access to the repository. In a public repository, the conversation and the delivery are public: do not write customer data in it.

**To open on your phone:** finished apps also go to the `gift-apps` branch. In **Settings, Pages**, choose this branch once, and each app gets its own address: `https://<user>.github.io/<repository>/<name>/`. Or upload the files to your own hosting.

## Using it in the terminal

Requires Python 3.11 or newer. For websites and apps, also Node.js and Google Chrome.

```
pip install gift-fusion
npm install -g playwright-core
fusion
```

The `fusion` command asks for the idea, shows the specification and waits for your yes. `fusion --help` shows the rest, and `fusion instalar` adds the start button to the repository in the current folder.

## The keys are yours

| Key name | Family | Where to create it |
|---|---|---|
| `GROQ_API_KEY` | OpenAI (open model) | [console.groq.com](https://console.groq.com/keys) |
| `GEMINI_API_KEY` | Google | [aistudio.google.com](https://aistudio.google.com/apikey) |
| `OPENROUTER_API_KEY` | several, free models only | [openrouter.ai](https://openrouter.ai/keys) |
| `MISTRAL_API_KEY` | Mistral | [console.mistral.ai](https://console.mistral.ai/) |
| `CLAUDE_CODE_OAUTH_TOKEN` | Anthropic, through your Claude subscription | command `claude setup-token` |

The keys stay in your environment or in your repository's secrets, never in the code. The generated code runs without access to them. Free limits belong to each provider: when one refuses, Gift FUSION tries the next; if none answers, it stops and says so.

## Architecture

<!-- IMAGEM opcional da arquitetura, 1600 x 900, no lugar do desenho abaixo -->

```mermaid
flowchart LR
  I[Your idea] --> E[Specification]
  E -->|you approve| B[AI 1 builds]
  E --> T[AI 2 writes tests, without seeing the code]
  B --> P{Computer tests for real}
  T --> P
  P -->|failed, up to 3 times| B
  P -->|passed| D[Files, tests and report]
```

1. **You describe the idea** in simple sentences. One AI writes the specification and another points out what was missed. You see what is confirmed, inferred, pending and in conflict, with up to three questions. Nothing is built before you approve.
2. **One AI builds.**
3. **Another, from a different family, writes tests to break it**, from the specification only, without seeing the code.
4. **The computer really tests.** Websites and apps are used in a real browser, on a phone screen: filling in, tapping, closing and reopening, long text, corrupted data. If something fails, it goes back to building, at most three times.
5. **You receive** the files, the tests and a report with the result and the measured usage. And Gift FUSION shuts off.

It only works when you press start or reply in the conversation it opened. Nothing runs on a schedule.

## What it says at the end

(The words are shown as the tool prints them.)

- **pronto** (ready): passed all tests, and the tests can tell the program apart from an empty one.
- **reprovado** (failed): still failing after three fixes. The report shows where.
- **sem_prova** (no proof): no AI was available or the tests were weak. It is never presented as ready.

## Current limits

- Data stays on the user's device. Login, payment and data shared between devices need a server, which it does not create yet: it shows up as pending in the specification.
- The app is installed through the browser, not through the Play Store or the App Store.
- Through Muse, only websites and apps, and whoever builds also writes the tests. Your yes on the summary is the main protection against a misunderstood idea.
- Passing the tests does not guarantee a defect-free program. Use it before trusting it with important data.

## Skills that come with the app

Short step-by-step methods, with origin and license. The ones that match the idea go to whoever is building.

```
fusion skills                      # lists all
fusion skills "app com login"      # shows the ones that fit your idea
fusion skills --atualizar          # downloads new ones
```

## Sister projects

[Auditoria Sentinela](https://github.com/gazzire/auditoria-sentinela), [Anti Surto](https://github.com/gazzire/anti-surto) and [Conexão Viva](https://github.com/gazzire/conexao-viva) check what an AI states in text. Gift FUSION checks programs, running. They are independent; here Sentinela checks, on every change, that the delivery report only states what was measured.

The previous process is kept in [arquivo-2026-12-22-main](https://github.com/gazzire/fusion/tree/arquivo-2026-12-22-main) and [arquivo-2026-12-22-semente](https://github.com/gazzire/fusion/tree/arquivo-2026-12-22-semente).
