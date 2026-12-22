# tocador_google_drive

Reproduz músicas que já estejam sincronizadas localmente a partir de uma pasta do Google Drive.

## Veredito: sem_prova

ninguém respondeu no papel 'constroi': groq-gpt-oss: app.py usa subprocess, que abre rede ou outro programa; openrouter-glm: HTTP 429; openrouter-nemotron: app.py usa subprocess, que abre rede ou outro programa; gemini-flash-lite: app.py usa subprocess, que abre rede ou outro programa; openrouter-gemma: HTTP 429; claude: app.py usa subprocess, que abre rede ou outro programa

- Testes: 0, falhas: 0, correções: 0
- Construiu: openai. Testou: ninguém.
- Chamadas: 15, fichas: 36398, tempo: 141 s

## Como usar

Execute o programa com `python app.py`. Um menu numerado será exibido:
1) Listar músicas cadastradas
2) Adicionar música (informar título e caminho local)
3) Remover música
4) Tocar música (escolher pelo número da lista)
5) Ver todas as músicas armazenadas (mesmo que a opção 1)
6) Sair
Digite o número da opção desejada e siga as instruções na tela.

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- Definir se o usuário quer que o programa procure arquivos automaticamente na pasta sincronizada ou se ele adicionará manualmente cada música.
